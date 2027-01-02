#include "BattleVFX.h"

#include "ShipCatalog.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "FighterPawn.h"
#include "FighterProjectile.h"
#include "GameConfig.h"
#include "GameMenu.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"

namespace
{
    // One dynamic section per material. Reuse its index buffer as the number
    // of rounds changes. Unused quads are degenerate and generate no fragments.
    struct FQuadBatch
    {
        TWeakObjectPtr<UProceduralMeshComponent> Mesh;
        TArray<FVector> Positions;
        TArray<FVector> Normals;
        TArray<FVector2D> Coords;
        TArray<FVector2D> Params;
        TArray<FColor> Colors;
        int32 Capacity = 0;
        int32 Used = 0;
        int32 Previous = 0;

        void Init(AActor* Owner, const TCHAR* Name, int32 Order)
        {
            auto* Component = NewObject<UProceduralMeshComponent>(Owner, Name);
            Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Component->SetGenerateOverlapEvents(false);
            Component->SetCastShadow(false);
            Component->SetCanEverAffectNavigation(false);
            Component->SetTranslucentSortPriority(Order);
            Component->SetupAttachment(Owner->GetRootComponent());
            const FString Path = FString::Printf(TEXT("/Game/Materials/M_%s.M_%s"), Name, Name);
            UMaterialInterface* Material = LoadObject<UMaterialInterface>(nullptr, *Path);
            if (!ensureMsgf(Material, TEXT("Missing effect material %s"), *Path)) return;
            Component->SetMaterial(0, Material);
            Component->RegisterComponent();
            Mesh = Component;
        }

        void Quad(FVector A, FVector B, FVector LeftA, FVector LeftB, FLinearColor Color,
                  float Style, float Gain, float U0 = 0.f, float U1 = 1.f)
        {
            const int32 Index = Used;
            Used += 4;
            if (Used > Positions.Num())
            {
                const int32 Size = FMath::Max(64, 2 * Positions.Num());
                Positions.SetNumZeroed(Size);
                Coords.SetNumZeroed(Size);
                Params.SetNumZeroed(Size);
                Colors.SetNumZeroed(Size);
            }
            Positions[Index] = A - LeftA;
            Positions[Index+1] = A + LeftA;
            Positions[Index+2] = B - LeftB;
            Positions[Index+3] = B + LeftB;
            Coords[Index] = FVector2D(U0,0);
            Coords[Index+1] = FVector2D(U0,1);
            Coords[Index+2] = FVector2D(U1,0);
            Coords[Index+3] = FVector2D(U1,1);
            const FColor Packed = Color.ToFColor(false);
            for (int32 I = Index; I < Used; ++I)
            {
                Colors[I] = Packed;
                Params[I] = FVector2D(Style, Gain);
            }
        }

        void Panel(FVector A, FVector B, FVector LeftA, FVector LeftB, FVector Normal,
                   FLinearColor Color, float Emissive)
        {
            Quad(A,B,LeftA,LeftB,Color,Emissive,1.f);
            if (Normals.Num() < Positions.Num()) Normals.SetNumZeroed(Positions.Num());
            for (int32 I=Used-4; I<Used; ++I) Normals[I] = Normal;
        }

        void Flush()
        {
            UProceduralMeshComponent* Primitive = Mesh.Get();
            if (!Primitive || (!Used && !Previous)) { Used = 0; return; }
            for (int32 I = Used; I < Previous; ++I) Positions[I] = FVector::ZeroVector;
            if (Capacity != Positions.Num())
            {
                Capacity = Positions.Num();
                TArray<int32> Indices;
                Indices.Reserve(6*Capacity/4);
                for (int32 I = 0; I < Capacity; I += 4)
                {
                    Indices.Append({I,I+1,I+2, I+2,I+1,I+3});
                }
                Primitive->CreateMeshSection(0,Positions,Indices,Normals,Coords,Params,{},{},Colors,{},false);
            }
            else
            {
                Primitive->UpdateMeshSection(0,Positions,Normals,Coords,Params,{},{},Colors,{});
            }
            Previous = Used;
            Used = 0;
        }
    };

    struct FShotTrace
    {
        TWeakObjectPtr<AFighterProjectile> Source;
        TArray<FVector, TInlineAllocator<40>> Path;
        FVector Head;
        FVector Forward;
        EShotStyle Style;
        FLinearColor Color;
        float Scale;
        float Level = 1.f;
        bool bThreat = false;
        float Fade = 1.f;
        float Age = 0.f;
    };

    struct FDriveSample
    {
        FVector Position;
        FVector Ejection;
        float Age;

        FVector Drift() const
        {
            // Carry gas along the original nozzle direction as the ship turns.
            return Position + Ejection*(1.f-FMath::Exp(-5.4f*Age));
        }
    };

    struct FThrusterSet
    {
        TWeakObjectPtr<UStaticMeshComponent> Hull;
        TArray<FName, TInlineAllocator<6>> Sockets;
        FLinearColor Color;
        float Scale;
        float Throttle = .45f;
        float Strafe = 0.f;
        bool bOwnBoost = false; // Burns in its own colour under boost.
        bool bBoost = false;
        TArray<TArray<FDriveSample>> Wakes;
    };

    enum class EFlash : uint8 { Glint, Seeker, Ignition, Muzzle, Hit, Spark, Engine, Blast, Debris, Guide, Aperture, Core, Tip, Patch, Arc, Collar, Jet }; // The shader draws up to Collar.

    struct FParticle
    {
        FVector Origin;
        FVector Velocity;
        FLinearColor Color;
        float Size;
        float Lifetime;
        EFlash Type;
        float Age = 0.f;
        FVector Drift = FVector::ZeroVector;
        float Roll = 0.f;
    };

    struct FChunk
    {
        FVector Position;
        FVector Velocity;
        FQuat Turn;
        FVector SpinAxis;
        FVector Half;
        FLinearColor Paint;
        float Spin;
        float Life;
        float Taper;
        float Age = 0.f;
    };

    struct FShieldSkin
    {
        TWeakObjectPtr<UStaticMeshComponent> Hull;
        FVector3f Contact;
        float Life;
        float Age = 0.f;
    };

    struct FShotProfile
    {
        float Tail;
        float HalfWidth;
        float Halo;
        float Gain;
    };

    FShotProfile Profile(EShotStyle Style)
    {
        switch (Style)
        {
            case EShotStyle::TwinLaser: return {6900, 245, 410, 1.42f};
            case EShotStyle::Beam:   return {4100, 250, 190, 1.05f};
            case EShotStyle::Ion:    return {1750, 320, 360, 1.1f};
            case EShotStyle::Salvo:  return {2300, 290, 360, 1.15f};
            case EShotStyle::Pulse:  return {1150, 290, 260, 1.1f};
            case EShotStyle::Seeker: return {2900, 330, 430, 1.05f};
            case EShotStyle::Rocket: return {3300, 250, 300, 1.05f};
            default:                 return {1350, 250, 230, 1.05f};
        }
    }
}

struct FBattleVisuals
{
    FQuadBatch Ribbons;
    FQuadBatch Flares;
    FQuadBatch Jets;
    FQuadBatch Missiles;
    TArray<FShotTrace> Shots;
    TArray<FThrusterSet> Drives;
    TArray<FParticle> Particles;
    TArray<FShieldSkin> Skins;
    TArray<FChunk> Chunks;
    FRandomStream Random{19461};
    FVector Eye, Right, Up;
    float Focal = 1300.f;

    FVector Side(FVector Position, FVector Direction) const
    {
        const FVector Cross = FVector::CrossProduct(Eye-Position, Direction);
        return Cross.GetSafeNormal(UE_SMALL_NUMBER, Right);
    }

    void Flare(FVector P, float Radius, FLinearColor Color, EFlash Type, float Gain, float Stretch = 1.f, float Roll = 0.f)
    {
        FVector X = Right, Y = Up;
        if (Roll != 0.f)
        {
            float S, C;
            FMath::SinCos(&S,&C,Roll);
            X = Right*C + Up*S;
            Y = Up*C - Right*S;
        }
        const FVector Span = X * Radius * Stretch;
        Flares.Quad(P-Span, P+Span, Y*Radius, Y*Radius, Color, float(Type), Gain);
    }

    // A finned, rolling missile body. Stack short frusta along the flight
    // direction so all rockets can share one opaque draw in either camera.
    void DrawRocket(const FShotTrace& Shot)
    {
        const FVector Forward = Shot.Forward;
        const FVector Radial = FVector::CrossProduct(FVector::UpVector,Forward).GetSafeNormal();
        const FVector Axis = Forward * Shot.Scale;
        constexpr int32 Faces = 8;
        const float HalfAngle = PI/Faces;
        const float Chord = FMath::Sin(HalfAngle);
        const float Apothem = FMath::Cos(HalfAngle);
        const FLinearColor Alloy(.64f,.74f,.85f);
        const FLinearColor Carbon(.058f,.082f,.122f);
        for (int32 I=0; I<Faces; ++I)
        {
            float S, C;
            FMath::SinCos(&S, &C, I*2.f*HalfAngle + Shot.Age*2.35f);
            const FVector Normal = Radial*C + FVector::UpVector*S;
            const FVector Out = Normal*Shot.Scale;
            const FVector Across = FVector::CrossProduct(Forward,Normal);
            auto Band = [&](float A, float B, float R0, float R1, FLinearColor Hue, float Glow = 0.f)
            {
                const FVector Start = Shot.Head + Axis*A + Out*(Apothem*R0);
                const FVector End = Shot.Head + Axis*B + Out*(Apothem*R1);
                const FVector N = (Normal*(B-A) + Forward*((R0-R1)*Apothem)).GetSafeNormal();
                Missiles.Panel(Start,End,Across*(R0*Shot.Scale*Chord),Across*(R1*Shot.Scale*Chord),N,Hue,Glow);
            };
            Band(-255,-213,46,37,Carbon);
            Band(-213,-179,40,59,Shot.Color,1.9f);
            Band(-179,-62,59,59,Carbon);
            Band(-62,54,59,59,Alloy);
            Band(54,85,59,59,Shot.Color,1.25f);
            Band(85,148,59,22,Alloy);
            Band(148,162,22,0,Shot.Color,1.6f);
            if (I % 2 == 0)
            {
                Missiles.Panel(Shot.Head-Axis*86+Out*48,Shot.Head-Axis*175+Out*143,
                               Axis*71,Axis*39,Across,Alloy,.06f);
                Missiles.Panel(Shot.Head-Axis*175+Out*143,Shot.Head-Axis*184+Out*158,
                               Axis*39,Axis*35,Across,Shot.Color,1.4f);
            }
        }
    }

    void DrawChunk(const FChunk& Chunk)
    {
        if (Chunk.Half.X*Focal < 1.5*FVector::Distance(Chunk.Position,Eye)) return; // Finer than a pixel or two.
        const float Heat = FMath::Square(FMath::Max(0.f,1.f-Chunk.Age/2.6f));
        // Burn up at the end instead of blinking out.
        const FVector Half = Chunk.Half * FMath::Min(1.f,(Chunk.Life-Chunk.Age)*1.4f);
        const FQuat Turn = FQuat(Chunk.SpinAxis,Chunk.Spin*Chunk.Age)*Chunk.Turn;
        const FVector AxisX = Turn.GetAxisX(), AxisY = Turn.GetAxisY(), AxisZ = Turn.GetAxisZ();
        const FVector X = AxisX*Half.X, Y = AxisY*Half.Y, Z = AxisZ*Half.Z, Tip = Y*Chunk.Taper;
        const FLinearColor Inside(.10f,.10f,.11f);
        const FLinearColor Ember(1,.30f,.045f);
        const FVector Tail = Chunk.Position-X, Nose = Chunk.Position+X;
        for (float Side : {-1.f,1.f})
        {
            Missiles.Panel(Tail+Z*Side,Nose+Z*Side,Y,Tip,AxisZ*Side,Side > 0 ? Chunk.Paint : Inside,0.f);
            Missiles.Panel(Tail+Y*Side,Nose+Tip*Side,Z,Z,AxisY*Side,Inside,0.f);
        }
        const FLinearColor Edge = FMath::Lerp(Inside,Ember,FMath::Sqrt(Heat));
        Missiles.Panel(Nose-Tip,Nose+Tip,Z,Z,AxisX,Edge,5.f*Heat);
        Missiles.Panel(Tail-Y,Tail+Y,Z,Z,-AxisX,Edge,3.f*Heat);
        if (Heat > .04f && Chunk.Taper > .35f)
        {
            // Half of the plates trail a thin flame.
            const FVector Back = Chunk.Velocity.GetSafeNormal();
            const float Width = Chunk.Half.Y*.55f;
            Flares.Quad(Chunk.Position,Chunk.Position-Back*Chunk.Half.X*(2.f+5.f*Heat),Side(Chunk.Position,Back)*Width,Side(Chunk.Position,Back)*Width,
                        Ember,float(EFlash::Spark),.75f*Heat);
        }
    }

    void DrawShot(FShotTrace& Trace, bool bAlive, float Dt)
    {
        const FVector Heading = Trace.Forward;
        const EShotStyle Style = Trace.Style;
        FVector Start = Trace.Head;
        if (Style == EShotStyle::Rocket)
        {
            Start -= Heading * (255.f * Trace.Scale);
            if (Trace.Age == 0.f) Trace.Path[0] -= Heading * (255.f * Trace.Scale);
            if (bAlive) DrawRocket(Trace);
        }
        Trace.Age += Dt;
        const FShotProfile Base = Profile(Style);
        const bool bGuided = Style == EShotStyle::Seeker || Style == EShotStyle::Rocket;
        // The tail is measured along the path, not in frame samples. A rocket
        // banks through its old exhaust even with an uneven frame rate.
        const float Length = Base.Tail * FMath::Sqrt(Trace.Scale);
        const float CmPerPixel = FVector::Distance(Start, Eye)/Focal;
        const float Width = FMath::Max(Base.HalfWidth * Trace.Scale, 6.4f * CmPerPixel);
        const float Halo = FMath::Max(Base.Halo * Trace.Scale, 9.5f * CmPerPixel);
        const float Gain = Base.Gain * Trace.Fade * Trace.Level;
        if (Style == EShotStyle::TwinLaser)
        {
            if (!bAlive)
            {
                Trace.Fade = 0.f;
                return;
            }
            const FVector End = Trace.Source->GetBeamEnd();
            const FVector Axis = Side(Start,Heading);
            const float Power = Gain * (1.f + .08f*FMath::Sin(Trace.Age*52.f));
            const float EndWidth = FMath::Max(Base.HalfWidth * Trace.Scale,
                6.4f * float(FVector::Distance(End, Eye)/Focal));
            // Use the hot part of the laser shader for the entire unbroken strand.
            Ribbons.Quad(Start,End,Axis*Width,Axis*EndWidth,Trace.Color,float(Style),Power,.54f,0.f);
            Flare(Start,Halo*1.14f,Trace.Color,EFlash::Muzzle,Power,1.55f);
            const bool Hit = Trace.Source->bBeamHitting;
            Flare(End,EndWidth*(Hit ? 2.6f : .8f),Hit ? FLinearColor(1,.48f,.1f) : Trace.Color,EFlash::Glint,Power,2.1f);
            return;
        }
        if (bAlive)
        {
            const EFlash Type = Style == EShotStyle::Seeker ? EFlash::Seeker :
                                Style == EShotStyle::Rocket ? EFlash::Ignition :
                                Style == EShotStyle::Salvo || Style == EShotStyle::Ion ? EFlash::Glint : EFlash::Tip;
            Flare(Start, Halo, Trace.Color, Type, Gain*(Trace.bThreat ? 1.35f : 1.f));
        }
        FVector A = Start;
        FVector LeftA = Side(A,Heading)*Width;
        float Travel = 0;
        for (int32 I = Trace.Path.Num()-1; I >= 0; --I)
        {
            FVector B = Trace.Path[I];
            const float Span = FVector::Distance(A,B);
            if (Span < .5f) continue;
            const float Step = FMath::Min(Length-Travel,Span);
            if (Span > Step) B = FMath::Lerp(A,B,Step/Span);
            const FVector Tangent = (I > 0) ? (A-Trace.Path[I-1]).GetSafeNormal() : (A-B).GetSafeNormal();
            FVector LeftB = Side(B,Tangent)*Width;
            if (FVector::DotProduct(LeftB,LeftA) < 0) LeftB = -LeftB;
            Ribbons.Quad(A, B, LeftA, LeftB, Trace.Color, float(Style)+(Trace.bThreat ? .25f : 0.f), Gain, Travel/Length, (Travel+Step)/Length);
            Travel += Step;
            if (Travel >= Length - .1f)
            {
                if (I > 0) Trace.Path.RemoveAt(0,I,EAllowShrinking::No);
                break;
            }
            A = B;
            LeftA = LeftB;
        }
        if (bAlive && bGuided && FVector::DistSquared(Trace.Path.Last(),Start) > 155.0*155.0)
        {
            Trace.Path.Add(Start);
        }
        if (!bAlive) Trace.Fade -= Dt * (bGuided ? 5.0f : 19.0f);
    }

    void DrawWake(TArray<FDriveSample>& Path, const FThrusterSet& Drive, FVector Nozzle, FVector Ejection, float Width, float Dt)
    {
        const float Life = Drive.bBoost ? .64f : .34f;
        for (FDriveSample& Sample : Path) Sample.Age += Dt;
        Path.RemoveAll([Life](const FDriveSample& Sample) { return Sample.Age >= Life; });
        if (Drive.bBoost || (Drive.Scale <= 1.65f && Drive.Throttle > .35f))
        {
            // Discard the path on a camera reset or teleport. Sample by
            // distance to avoid piling overlapping segments on a slow ship.
            if (Path.Num() && FVector::DistSquared(Nozzle,Path.Last().Position) > 2500.*2500.) Path.Reset();
            if (!Path.Num() || FVector::DistSquared(Nozzle,Path.Last().Position) >= 55.*55.)
            {
                Path.Add({Nozzle,Ejection,0.f});
            }
        }
        if (Path.Num() < 2) return;
        FVector A = Path.Last().Drift();
        FVector B = Path[Path.Num()-2].Drift();
        FVector LeftA = Side(A,A-B)*Width;
        for (int32 I=Path.Num()-1; I>0; --I)
        {
            const FVector Next = I>1 ? Path[I-2].Drift() : B;
            FVector LeftB = Side(B,A-Next)*Width;
            if (FVector::DotProduct(LeftB,LeftA) < 0.f) LeftB *= -1.;
            Jets.Quad(A,B,LeftA,LeftB,Drive.bBoost && !Drive.bOwnBoost ? FLinearColor(.18f,.55f,1.f) : Drive.Color,
                      2.f,Drive.bBoost ? 1.f : .38f*Drive.Throttle*Drive.Throttle,Path[I].Age/Life,Path[I-1].Age/Life);
            LeftA = LeftB;
            A = B;
            B = Next;
        }
    }

    void DrawDrive(FThrusterSet& Drive, const UStaticMeshComponent* Hull, float Dt)
    {
        if (Drive.Throttle <= 0 || !Hull->IsVisible() || !Hull->GetOwner() || Hull->GetOwner()->IsHidden())
        {
            Drive.Wakes.Reset();
            return;
        }
        if ((Drive.bBoost || Drive.Scale <= 1.65f) && !Drive.Wakes.Num()) Drive.Wakes.SetNum(Drive.Sockets.Num());
        const FSpaceGameConfig& Cfg = FSpaceGameConfig::Get();
        const float StrafeMag = FMath::Abs(Drive.Strafe);
        const float PushDirSign = StrafeMag > 0.05f ? -FMath::Sign(Drive.Strafe) : 0.f;
        const FVector HullRight = Hull->GetRightVector();

        for (int32 I=0; I<Drive.Sockets.Num(); ++I)
        {
            const FTransform Socket = Hull->GetSocketTransform(Drive.Sockets[I], RTS_World);
            const float Scale = Drive.Scale * Socket.GetScale3D().GetAbsMax();
            const FVector Origin = Socket.GetLocation() + HullRight * (PushDirSign * Scale * Cfg.StrafeNozzleShift * StrafeMag);
            const FVector BaseDir = Socket.GetUnitAxis(EAxis::X);
            const float LocalY = static_cast<float>(Hull->GetSocketTransform(Drive.Sockets[I], RTS_Component).GetLocation().Y);
            const float SideBoost = (PushDirSign != 0.f && LocalY * PushDirSign > 10.f) ? (1.f + Cfg.StrafeMainSideBoost * StrafeMag) : 1.f;
            const float StrafeEngage = 1.f + 0.18f * StrafeMag;
            const FVector Direction = PushDirSign != 0.f
                ? (BaseDir + HullRight * (PushDirSign * Cfg.StrafePlumeDeflection * StrafeMag)).GetSafeNormal()
                : BaseDir;
            const float Power = Drive.Throttle;
            const float Length = Scale*(310.f + 564.f*Power)*(Drive.bBoost ? 1.92f : 1.f)*SideBoost*StrafeEngage;
            const float Diameter = Scale*(152.f + 65.f*Power)*(Drive.bBoost ? 1.16f : 1.f);
            const FLinearColor Color = Drive.bBoost && !Drive.bOwnBoost ? FLinearColor(.095f,.235f,1.f) : Drive.Color;
            const float CameraScale = FMath::Min(1.0, FVector::Distance(Eye,Origin)/(2200.0*Scale+0.001));
            const FVector Start = Origin - Direction*Scale*16.f;
            const FVector Axis = Side(Start,Direction);
            const FVector End = Origin + Direction*Length*CameraScale;
            const float PowerGlow = (Drive.bBoost ? 1.32f : (.78f + .3f*Power)) * (SideBoost > 1.f ? 1.22f : 1.f);
            Jets.Quad(Start,End,Axis*Diameter,Axis*Diameter,Color,Drive.bBoost ? 1.f : 0.f,PowerGlow);
            Flare(Origin, Diameter*1.58f, Color, EFlash::Engine, PowerGlow, 1.28f);
            if (Drive.Wakes.Num())
            {
                DrawWake(Drive.Wakes[I],Drive,Origin + Direction*Scale*360.f,
                         Direction*Scale*670.f, Scale*(Drive.bBoost ? 195.f : 72.f), Dt);
            }
        }
    }

    void DrawParticle(const FParticle& Particle)
    {
        const float T = Particle.Age/Particle.Lifetime;
        const float Glow = (1.f-T)*(1.f-T);
        if (Particle.Type == EFlash::Guide)
        {
            const FVector SideAxis = Side(Particle.Origin, Particle.Velocity)*26;
            Ribbons.Quad(Particle.Origin, Particle.Origin+Particle.Velocity, SideAxis, SideAxis, Particle.Color, 8.f, .12f);
            return;
        }
        if (Particle.Type == EFlash::Collar)
        {
            // Around the barrel, tipped toward the camera so that it also reads from above.
            const FVector P = Particle.Origin + Particle.Drift*Particle.Age;
            const FVector Facing = (Particle.Velocity + (Eye-P).GetSafeNormal()*1.1).GetSafeNormal();
            const FVector X = FVector::CrossProduct(Facing,Particle.Velocity).GetSafeNormal(UE_SMALL_NUMBER,Right)*Particle.Size;
            const FVector Y = FVector::CrossProduct(Facing,X.GetSafeNormal())*Particle.Size;
            Flares.Quad(P-X,P+X,Y,Y,Particle.Color,float(Particle.Type),1-T);
            return;
        }
        if (Particle.Type == EFlash::Jet)
        {
            // Roll holds the slenderness of the flame.
            const FVector P = Particle.Origin + Particle.Drift*Particle.Age;
            const FVector Half = Side(P,Particle.Velocity)*Particle.Size*Particle.Roll*(1-.5f*T);
            Ribbons.Quad(P,P+Particle.Velocity*Particle.Size*(.75f+.25f*T),Half,Half,Particle.Color,7.f,Glow);
            return;
        }
        if (Particle.Type == EFlash::Arc)
        {
            const FVector Width = Side(Particle.Origin, Particle.Velocity)*Particle.Size;
            Ribbons.Quad(Particle.Origin, Particle.Origin+Particle.Velocity, Width, Width, Particle.Color, 0.f, 2.2f*(1.f-T), .18f, .30f); // The even middle of a needle round.
            return;
        }
        if (Particle.Type == EFlash::Aperture || Particle.Type == EFlash::Core)
        {
            Flare(Particle.Origin, Particle.Size, Particle.Color, EFlash::Glint, 2.4f*Glow, Particle.Type == EFlash::Core ? 1.f : 4.2f);
            return;
        }
        const bool Debris = Particle.Type == EFlash::Debris;
        if (Particle.Type == EFlash::Spark || Debris)
        {
            // Fragments shed speed in the expanding cloud. Both ends are
            // points on the same trajectory, so streaks align with motion.
            const float Drag = Debris ? .55f : 2.2f;
            const float Front = (1.f-FMath::Exp(-Drag*Particle.Age))/Drag;
            const float Back = (1.f-FMath::Exp(-Drag*FMath::Max(Particle.Age-(Debris ? .075f : .062f),0.f)))/Drag;
            const FVector A = Particle.Origin + Particle.Velocity*Front + Particle.Drift*Particle.Age;
            const FVector B = Particle.Origin + Particle.Velocity*Back + Particle.Drift*Particle.Age;
            const FVector Axis = Side(A,Particle.Velocity);
            const float W = FMath::Max(Particle.Size*(1-.55f*T)*FMath::Min(1.f,.35f+5.f*T),float(FVector::Distance(A,Eye)/Focal)*2.4f);
            Flares.Quad(A+Particle.Velocity.GetSafeNormal()*W,B,Axis*W,Axis*W,Particle.Color,float(EFlash::Spark),(1-T)*(Debris ? .5f+.5f*FMath::Abs(FMath::Sin(Particle.Age*18+Particle.Size)) : 1.f));
        }
        else
        {
            const bool bMuzzle = Particle.Type == EFlash::Muzzle;
            const float Radius = Particle.Size * (bMuzzle ? 1.f-.35f*T : 0.63f+T);
            Flare(Particle.Origin + Particle.Drift*Particle.Age, Radius, Particle.Color, Particle.Type, Glow, 1.f, Particle.Roll);
            if (bMuzzle)
            {
                const FVector Direction = Particle.Velocity;
                const FVector Start = Particle.Origin + Particle.Drift*Particle.Age;
                const FVector Half = Side(Start,Direction) * Radius * .54f;
                Ribbons.Quad(Start,Start+Direction*Radius*1.35f,
                             Half,Half,Particle.Color,7.f,Glow);
            }
        }
    }
};

void UBattleVFX::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);
    if (GetWorld()->IsGameWorld() && FApp::CanEverRender())
    {
        State = MakeShared<FBattleVisuals>();
    }
}

void UBattleVFX::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!State) return;
    FActorSpawnParameters Params;
    Params.ObjectFlags |= RF_Transient;
    AActor* Owner = World.SpawnActor<AActor>(Params);
    if (!Owner) return;
    auto* Root = NewObject<USceneComponent>(Owner);
    Owner->SetRootComponent(Root);
    Root->RegisterComponent();
    State->Ribbons.Init(Owner, TEXT("PlasmaBolt"), 5);
    State->Flares.Init(Owner, TEXT("EnergyOrb"), 6);
    State->Jets.Init(Owner, TEXT("EnginePlume"), 3);
    State->Missiles.Init(Owner, TEXT("Missile"), 0);
    DrawHandle = FWorldDelegates::OnWorldPostActorTick.AddUObject(this, &UBattleVFX::Render);
}

void UBattleVFX::Deinitialize()
{
    FWorldDelegates::OnWorldPostActorTick.Remove(DrawHandle);
    State.Reset();
    Super::Deinitialize();
}

void UBattleVFX::TraceRound(AFighterProjectile* Shot, FLinearColor Color, float Scale)
{
    if (!State || !Shot) return;
    auto& Trace = State->Shots.Emplace_GetRef();
    Trace.Source = Shot;
    Trace.Style = Shot->GetStyle();
    Trace.Scale = Scale;
    Trace.Color = Color;
    // Your own shots lead, threats pulse and the rest of your fleet steps back.
    const AFighterPawn* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(),0));
    if (Pilot && Shot->GetOwner() && !Shot->IsPlayerOwned() && Shot->SourceFaction == Pilot->GetFaction()) Trace.Level = .68f;
    Trace.Head = Shot->GetActorLocation();
    Trace.Forward = Shot->GetActorForwardVector();
    Trace.Path.Add(Trace.Head - Trace.Forward * 85.0);
}

void UBattleVFX::AttachEngines(UStaticMeshComponent* Hull, FLinearColor Color, float Scale)
{
    if (!State || !Hull) return;
    State->Drives.RemoveAllSwap([Hull](const FThrusterSet& Item) { return Item.Hull == Hull; });
    if (Scale <= 0.f) return;
    FThrusterSet Set;
    Set.Hull = Hull;
    Set.Color = Color;
    Set.bOwnBoost = Color == FShipCatalog::FactionAccent(EShipFaction::Syrrith) || Color == FShipCatalog::FactionAccent(EShipFaction::Ozuun) ||
        Color == FShipCatalog::FactionAccent(EShipFaction::Aurean);
    Set.Scale = Scale;
    for (FName Name : Hull->GetAllSocketNames())
    {
        if (Name.ToString().StartsWith(TEXT("Engine_"))) Set.Sockets.Add(Name);
    }
    if (Set.Sockets.Num()) State->Drives.Add(MoveTemp(Set));
}

void UBattleVFX::CutEngine(UStaticMeshComponent* Hull, FName Socket)
{
    if (!State) return;
    for (auto& Drive : State->Drives)
        if (Drive.Hull == Hull) Drive.Sockets.Remove(Socket);
}

void UBattleVFX::Throttle(UStaticMeshComponent* Hull, float Power, bool bBoost, float Strafe)
{
    if (!State) return;
    for (auto& Drive : State->Drives)
    {
        if (Drive.Hull == Hull)
        {
            Drive.Throttle = FMath::Clamp(Power,0.f,1.f);
            Drive.bBoost = bBoost;
            Drive.Strafe = FMath::Clamp(Strafe,-1.f,1.f);
            break;
        }
    }
}

void UBattleVFX::Muzzle(FVector Origin, FVector Heading, FLinearColor Color, float Scale, EShotStyle Style, FVector Drift)
{
    if (!State || State->Particles.Num() > 1190) return;
    auto& Rng = State->Random;
    Heading = Heading.GetSafeNormal();
    const FVector Across = FVector::CrossProduct(FVector::UpVector,Heading).GetSafeNormal(UE_SMALL_NUMBER,FVector::RightVector);
    auto Add = [&](EFlash Type, FVector Direction, float Size, float Life, float Roll, FLinearColor Hue)
    {
        auto& Part = State->Particles.Add_GetRef({Origin,Direction,Hue,Size*Scale,Life,Type});
        Part.Roll = Roll;
        Part.Drift = Drift;
    };
    const FLinearColor Hot(1,.50f,.12f);
    switch (Style)
    {
    case EShotStyle::Beam: // A lance punches a ring and leaves a needle of light.
        Add(EFlash::Collar,Heading,330.f,.12f,0.f,Color);
        Add(EFlash::Jet,Heading,980.f,.09f,.10f,Color);
        break;
    case EShotStyle::Ion: // Heavy recoil vents to both sides.
        Add(EFlash::Collar,Heading,560.f,.17f,0.f,Color);
        Add(EFlash::Jet,Heading,520.f,.09f,.42f,Color);
        for (float Side : {-1.f,1.f}) Add(EFlash::Jet,(Across*Side-Heading*.45).GetSafeNormal(),430.f,.13f,.20f,Color);
        break;
    case EShotStyle::Salvo:
        Add(EFlash::Muzzle,Heading,430.f,.09f,Rng.FRandRange(-PI,PI),Color);
        Add(EFlash::Collar,Heading,620.f,.20f,0.f,Color);
        for (float Side : {-1.f,1.f}) Add(EFlash::Jet,(Across*Side+Heading*.35).GetSafeNormal(),460.f,.11f,.16f,FLinearColor(.5f,.22f,1));
        break;
    case EShotStyle::Rocket: // The motor lights behind the tube.
        Add(EFlash::Jet,-Heading,680.f,.16f,.20f,Hot);
        for (int32 I=0; I<5; ++I)
            Add(EFlash::Spark,(Rng.VRand()*.45-Heading)*Rng.FRandRange(2600.f,5200.f),22.f,Rng.FRandRange(.16f,.34f),0.f,Hot);
        break;
    case EShotStyle::Seeker:
        Add(EFlash::Collar,Heading,300.f,.15f,0.f,Color);
        Add(EFlash::Jet,-Heading,330.f,.11f,.30f,Color);
        break;
    case EShotStyle::Pulse:
        Add(EFlash::Jet,Heading,430.f,.07f,.30f,Color);
        break;
    default:
        Add(EFlash::Muzzle,Heading,400.f*Rng.FRandRange(.85f,1.15f),.07f,Rng.FRandRange(-PI,PI),Color);
    }
}

static float FlashLevel(const UWorld* World)
{
    const USpaceMenuSubsystem* Menu = USpaceMenuSubsystem::Get(World);
    return Menu ? Menu->GetFlashIntensity() : 1.f;
}

void UBattleVFX::Strike(FVector Origin, FVector Normal, FLinearColor Color, float Scale, bool bShield, FVector Drift)
{
    if (!State) return;
    auto& Parts = State->Particles;
    auto& Rng = State->Random;
    Normal = Normal.GetSafeNormal(UE_SMALL_NUMBER,FVector::UpVector);
    auto Add = [&](FParticle Part, float Roll = 0.f)
    {
        if (Parts.Num() >= 1200) return;
        Part.Drift = Drift;
        Part.Roll = Roll;
        Parts.Add(Part);
    };
    if (bShield)
    {
        // ShieldSkin lights the hull. Only a small flash stands on the contact point.
        Add({Origin,FVector::ZeroVector,FMath::Lerp(FLinearColor(.05f,.66f,1.f),Color,.18f),330.f*Scale,.10f,EFlash::Hit},Rng.FRandRange(-PI,PI));
        for (int32 I=0; I<5; ++I)
        {
            const FVector Along = FVector::VectorPlaneProject(Rng.VRand(),Normal).GetSafeNormal() + Normal*.25;
            Add({Origin,Along*Rng.FRandRange(2200.f,4600.f),FLinearColor(.25f,.85f,1.f),20.f*Scale,.20f,EFlash::Spark});
        }
        return;
    }
    Add({Origin,FVector::ZeroVector,FMath::Lerp(FLinearColor(1,.55f,.16f),Color,.22f),
         520.f*Scale*FMath::Lerp(.7f,1.f,FlashLevel(GetWorld())),.13f,EFlash::Hit},Rng.FRandRange(-PI,PI));
    const int32 Count = FMath::Clamp(FMath::RoundToInt(13.f*Scale),9,30);
    for (int32 I=0; I<Count; ++I)
    {
        const FVector Direction = (Normal + Rng.VRand()*.72).GetSafeNormal();
        const bool bChunk = I%6 == 0;
        Add({Origin,Direction*Rng.FRandRange(bChunk ? 1200.f : 3200.f,bChunk ? 2600.f : 9800.f)*FMath::Min(Scale,1.8f),
             bChunk ? FLinearColor(1,.30f,.03f) : FLinearColor(1,.55f,.13f),
             float((bChunk ? 44.f : Rng.FRandRange(14.f,26.f))*Scale),bChunk ? .75f : float(Rng.FRandRange(.16f,.42f)),EFlash::Spark});
    }
    // A scorch keeps glowing on the plating for a moment.
    Add({Origin,FVector::ZeroVector,FLinearColor(1,.24f,.03f),230.f*Scale,.85f,EFlash::Tip});
}

void UBattleVFX::ShieldSkin(UStaticMeshComponent* Hull, FVector Contact, FLinearColor Color, bool bFails)
{
    if (!State || !Hull) return;
    static TWeakObjectPtr<UMaterialInterface> Overlay;
    if (!Overlay.IsValid()) Overlay = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_ShieldSkin.M_ShieldSkin"));
    FShieldSkin* Skin = State->Skins.FindByPredicate([Hull](const FShieldSkin& Item) { return Item.Hull == Hull; });
    if (!Skin)
    {
        Skin = &State->Skins.AddDefaulted_GetRef();
        Skin->Hull = Hull;
        Hull->SetOverlayMaterial(Overlay.Get());
    }
    // Let a ripple get going before the next round of a burst replaces it.
    else if (!bFails && Skin->Age < .09f) return;
    Skin->Contact = FVector3f(Hull->GetComponentTransform().InverseTransformPosition(Contact));
    Skin->Age = 0.f;
    Skin->Life = bFails ? .55f : .38f;
    Color = FMath::Lerp(FLinearColor(.02f,.42f,1.f), Color, .10f);
    Hull->SetCustomPrimitiveDataVector4f(28, FVector4f(Color.R, Color.G, Color.B, bFails ? 1.f : 0.f));
}

void UBattleVFX::Wreckage(FVector Origin, FVector Drift, FLinearColor Paint, float HullLength)
{
    if (!State) return;
    auto& Rng = State->Random;
    constexpr int32 MaxChunks = 150;
    const int32 Count = FMath::Clamp(FMath::RoundToInt(HullLength/260.f),8,22);
    // The newest wreck matters most.
    if (const int32 Extra = State->Chunks.Num()+Count-MaxChunks; Extra > 0) State->Chunks.RemoveAt(0,Extra,EAllowShrinking::No);
    for (int32 I=0; I<Count; ++I)
    {
        auto& Chunk = State->Chunks.AddDefaulted_GetRef();
        const FVector Out = (Rng.VRand()*FVector(1,1,.45)).GetSafeNormal();
        const float Size = FMath::Min(HullLength,7000.f)*Rng.FRandRange(.010f,.032f);
        Chunk.Position = Origin + Out*HullLength*Rng.FRandRange(.02f,.18f);
        Chunk.Velocity = Out*Rng.FRandRange(500.f,2300.f)*FMath::Sqrt(FMath::Clamp(HullLength/1600.f,.8f,3.f)) + Drift*.6;
        Chunk.Turn = FQuat(Rng.VRand(),Rng.FRandRange(0.f,PI));
        Chunk.SpinAxis = Rng.VRand();
        Chunk.Spin = Rng.FRandRange(.8f,4.2f);
        Chunk.Half = FVector(Size*1.5f,Size*Rng.FRandRange(.35f,.9f),Size*Rng.FRandRange(.20f,.35f));
        Chunk.Taper = Rng.FRandRange(.05f,.7f);
        Chunk.Paint = Paint*Rng.FRandRange(.08f,.34f);
        Chunk.Life = Rng.FRandRange(4.5f,9.f);
    }
}

void UBattleVFX::Impact(FVector Origin, FLinearColor Color, float Scale, bool bExplosion)
{
    if (!State) return;
    auto& Parts = State->Particles;
    auto& Rng = State->Random;
    constexpr int32 MaxParticles = 1200;
    Parts.Add_GetRef({Origin,FVector::ZeroVector,Color,(bExplosion ? 1250.f : 470.f)*Scale,
               bExplosion ? .20f : .14f, bExplosion ? EFlash::Blast : EFlash::Hit}).Roll = bExplosion ? 0.f : Rng.FRandRange(-PI,PI);
    if (bExplosion)
    {
        Parts.Add({Origin, FVector::ZeroVector, FLinearColor(1,.87f,.62f), 1900.f*Scale*FlashLevel(GetWorld()), .10f, EFlash::Core});
        if (Scale >= .93f)
        {
            const int32 Count = FMath::Min(Scale >= 2.5f ? Rng.RandRange(45,90) : FMath::RoundToInt(9.f*Scale), MaxParticles-Parts.Num());
            for (int32 I=0; I<Count; ++I)
            {
                const bool Ember = I%4 == 0;
                const FVector Velocity = Rng.VRand() * (Ember ? 940.0 : Rng.FRandRange(3500, 11500));
                const float Size = static_cast<float>(Rng.FRandRange(25, Scale >= 2.5f ? 84 : 52));
                const float Lifetime = Ember ? static_cast<float>(Rng.FRandRange(2.2, 3.4)) : 1.6f;
                Parts.Add({Origin, Velocity, FLinearColor(1, .32f, .04f), Size, Lifetime, EFlash::Debris});
            }
        }
    }
    const int32 Budget = FMath::Max(0, MaxParticles - Parts.Num());
    const int32 Wanted = bExplosion ? FMath::Clamp(FMath::RoundToInt(45.f*Scale),32,115) : 11;
    const int32 Count = FMath::Min(Wanted, Budget);
    for (int32 I=0; I<Count; ++I)
    {
        FVector Direction = Rng.VRand();
        Direction.Z *= .62;
        const float Speed = Rng.FRandRange(2400.f, bExplosion ? 12600.f : 5900.f);
        const float Lifetime = Rng.FRandRange(.17f,bExplosion ? 1.46f : .39f);
        const float Size = I%7 == 0 ? Rng.FRandRange(28.f,44.f) : Rng.FRandRange(9.f,20.f);
        const FLinearColor Tint = bExplosion && I%3 == 0 ? FLinearColor(1.f,.64f,.105f) : Color;
        Parts.Add({Origin,Direction*Speed*FMath::Min(Scale,2.1f),Tint,Size*Scale,Lifetime,EFlash::Spark});
    }
}

void UBattleVFX::Render(UWorld* World, ELevelTick TickType, float Dt)
{
    if (!State || World != GetWorld() || TickType != LEVELTICK_All || World->IsPaused()) return;
    const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(World,0);
    if (!Camera) return;
    const APawn* Pilot = UGameplayStatics::GetPlayerPawn(World,0);
    const FRotationMatrix Frame(Camera->GetCameraRotation());
    FBattleVisuals& FX = *State;
    FX.Eye = Camera->GetCameraLocation();
    FX.Right = Frame.GetUnitAxis(EAxis::Y);
    FX.Up = Frame.GetUnitAxis(EAxis::Z);
    FX.Focal = 800.f / FMath::Max(.15f,FMath::Tan(FMath::DegreesToRadians(Camera->GetFOVAngle()*.5f)));

    for (int32 I = FX.Shots.Num()-1; I >= 0; --I)
    {
        FShotTrace& Trace = FX.Shots[I];
        AFighterProjectile* Source = Trace.Source.Get();
        if (Source)
        {
            Trace.Head = Source->GetActorLocation();
            Trace.Forward = Source->GetActorForwardVector();
            Trace.Style = Source->GetStyle();
            Trace.bThreat = Source->Tracks(Pilot);
        }
        FX.DrawShot(Trace, Source != nullptr, Dt);
        if (Trace.Fade <= 0.f) FX.Shots.RemoveAtSwap(I,1,EAllowShrinking::No);
    }
    for (int32 I = FX.Particles.Num()-1; I >= 0; --I)
    {
        FParticle& Particle = FX.Particles[I];
        FX.DrawParticle(Particle);
        Particle.Age += Dt;
        if (Particle.Age >= Particle.Lifetime) FX.Particles.RemoveAtSwap(I,1,EAllowShrinking::No);
    }
    for (int32 I = FX.Chunks.Num()-1; I >= 0; --I)
    {
        FChunk& Chunk = FX.Chunks[I];
        Chunk.Age += Dt;
        Chunk.Position += Chunk.Velocity*Dt;
        Chunk.Velocity *= FMath::Exp(-.45f*Dt);
        if (Chunk.Age >= Chunk.Life) FX.Chunks.RemoveAt(I,1,EAllowShrinking::No);
        else FX.DrawChunk(Chunk);
    }
    for (int32 I = FX.Skins.Num()-1; I >= 0; --I)
    {
        FShieldSkin& Skin = FX.Skins[I];
        UStaticMeshComponent* Hull = Skin.Hull.Get();
        Skin.Age += Dt;
        if (Hull) Hull->SetCustomPrimitiveDataVector4f(24, FVector4f(Skin.Contact, FMath::Min(1.f, Skin.Age/Skin.Life)));
        // Keep the overlay a little longer, since swapping it rebuilds the draw commands.
        if (Hull && Skin.Age < Skin.Life + 1.f) continue;
        if (Hull) Hull->SetOverlayMaterial(nullptr);
        FX.Skins.RemoveAtSwap(I,1,EAllowShrinking::No);
    }
    for (int32 I = FX.Drives.Num()-1; I >= 0; --I)
    {
        FThrusterSet& Drive = FX.Drives[I];
        if (const UStaticMeshComponent* Hull = Drive.Hull.Get()) FX.DrawDrive(Drive,Hull,Dt);
        else FX.Drives.RemoveAtSwap(I,1,EAllowShrinking::No);
    }
    FX.Ribbons.Flush();
    FX.Flares.Flush();
    FX.Jets.Flush();
    FX.Missiles.Flush();
}

void UBattleVFX::BayFlare(FVector Origin, FLinearColor Color, float Alpha)
{
    if (State) State->Particles.Add({Origin,{},Color,220.f+350.f*Alpha*(.8f+.2f*FMath::Sin(Alpha*20)),.015f,EFlash::Seeker});
}

void UBattleVFX::BeamCharge(FVector Origin, FVector Aim, float Alpha)
{
    if (!State) return;
    const FLinearColor Red(1,.035f,.015f);
    State->Particles.Add({Origin,{},Red,FMath::Lerp(620.f,180.f,Alpha),.016f,EFlash::Seeker});
    State->Particles.Add({Origin,{},FLinearColor::White,125.f*Alpha,.016f,EFlash::Glint});
    if (Alpha > .5833f) State->Particles.Add({Origin,Aim-Origin,Red,1.f,.012f,EFlash::Guide});
}

void UBattleVFX::EmitRcsJet(FVector Origin, FVector Direction, float Scale)
{
    if (State) State->Particles.Add({Origin,Direction,FLinearColor(.64f,.9f,1),480.f*Scale,.12f,EFlash::Muzzle});
}

void UBattleVFX::WarpFlare(FVector Origin, FLinearColor Color)
{
    if (State) State->Particles.Add({Origin,{},Color,1250.f,.22f,EFlash::Aperture});
}

void UBattleVFX::BeamSparks(FVector Origin, FVector Normal)
{
    if (!State) return;
    for (int32 I=0; I<5 && State->Particles.Num()<1200; ++I)
        State->Particles.Add({Origin,(Normal+State->Random.VRand()*.85)*4200,FLinearColor(1,.45f,.08f),42.f,.28f,EFlash::Spark});
}

void UBattleVFX::Lightning(FVector From, FVector To, FLinearColor Color)
{
    if (!State) return;
    constexpr int32 Steps = 9;
    const FVector Along = (To - From)/Steps;
    FVector Last = From;
    for (int32 I = 1; I <= Steps && State->Particles.Num() < 1200; ++I)
    {
        const FVector Next = I == Steps ? To : From + Along*I + State->Random.VRand()*Along.Size()*.55;
        const float Life = State->Random.FRandRange(.09f, .2f);
        State->Particles.Add({Last, Next - Last, Color, 170.f, Life, EFlash::Arc});
        Last = Next;
    }
    State->Particles.Add({From, {}, Color, 1500.f, .16f, EFlash::Seeker});
    State->Particles.Add({To, {}, Color, 800.f, .12f, EFlash::Seeker});
}

void UBattleVFX::Ring(FVector Centre, float Radius, FLinearColor Color, float Width)
{
    if (!State) return;
    constexpr int32 Sides = 56;
    FVector Last = Centre + FVector(Radius, 0, 0);
    for (int32 I = 1; I <= Sides && State->Particles.Num() < 1200; ++I)
    {
        float S, C;
        FMath::SinCos(&S, &C, I*UE_TWO_PI/Sides);
        const FVector Next = Centre + FVector(C, S, 0)*Radius;
        State->Particles.Add({Last, Next - Last, Color, Width, .001f, EFlash::Arc});
        Last = Next;
    }
}

void UBattleVFX::AimLine(FVector From, FVector To, FLinearColor Color)
{
    if (State && State->Particles.Num() < 1200) State->Particles.Add({From, To - From, Color, 26.f, .001f, EFlash::Arc});
}
