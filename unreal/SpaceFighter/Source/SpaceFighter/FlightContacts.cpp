#include "FlightDisplay.h"

#include "AIShip.h"
#include "CombatRegistry.h"
#include "FighterPawn.h"
#include "SpacePowerup.h"
#include "Hazards.h"
#include "GameConfig.h"
#include "EngineUtils.h"
#include "FighterProjectile.h"
#include "GameFramework/PlayerController.h"
#include "MissionOneDirector.h"

namespace FlightDisplay
{
    static bool Project(const FDisplay& D, const APlayerController& PC, FVector World, FVector2D& Screen)
    {
        if (!PC.ProjectWorldLocationToScreen(World,Screen,true)) return false;
        Screen /= D.Scale;
        return true;
    }

    static const FLinearColor Violet(.72f,.24f,1.f), Gold(1.f,.80f,.25f);

    static void Chevron(FDisplay& D, FVector2D Tip, FVector2D Dir, float Size, FLinearColor Hue)
    {
        const FVector2D Wing(-Dir.Y,Dir.X);
        for (float S : {-1.f,1.f})
        {
            const FVector2D Edge = Tip-Dir*Size+Wing*(S*Size*.68);
            D.Tri(Tip,Edge,Tip-Dir*(Size*.61),Hue);
        }
    }

    static void ElevationStem(FDisplay& D, const APlayerController& PC, const FVector& World,
                              const FVector2D& ScreenPos, FLinearColor BaseHue, float Opacity)
    {
        if (FMath::Abs(World.Z) <= 250.0) return;
        FVector2D Level;
        if (!Project(D, PC, FVector(World.X, World.Y, 0.0), Level)) return;
        const float Distance = FVector2D::Distance(ScreenPos, Level);
        const float Visibility = FMath::Clamp((Distance - 10.f) / 22.f, 0.f, 1.f) * Opacity;
        if (Visibility <= 0.02f) return;
        const FLinearColor Hue = Alpha(BaseHue, Visibility);
        const FVector2D Axis = (Level - ScreenPos).GetSafeNormal();
        for (float T = 14.f; T < Distance - 7.f; T += 8.f)
        {
            D.Line(ScreenPos + Axis * T, ScreenPos + Axis * FMath::Min(Distance - 5.f, T + 3.5f), Hue, 1.25f);
        }
        D.Arc(Level, 4.5f, 0, 360, Hue, 1.2f);
    }

    static void TargetLock(FDisplay& D, const AFighterPawn& Pawn, APlayerController& PC,
                           const AAIShip& Contact, FVector2D P, float Radius)
    {
        const float Snap = Pawn.LockAcquireTimer/.18f;
        Radius += 20.f*Snap;
        for (float Angle : {0.f,90.f,180.f,270.f})
        {
            D.Arc(P,Radius,Angle-20,Angle+20,Alpha(Ink,.76f),5.4f);
            D.Arc(P,Radius,Angle-20,Angle+20,Snap > .45f ? Ice : Amber,2.4f);
            D.Line(P+Polar(Angle,Radius-2),P+Polar(Angle,Radius+4),Ice,1.9f);
        }
        float LabelY = P.Y + Radius + 38.f < D.H-120.f ? P.Y+Radius+26 : P.Y-Radius-29;
        if (P.X < 575 || P.X > D.W-610) LabelY = FMath::Max(214.f,LabelY);
        else LabelY = FMath::Max(72.f,LabelY);
        const float LabelX = FMath::Clamp(float(P.X),124.f,D.W-124.f);
        const float Dist = FVector::Dist(Pawn.GetActorLocation(),Contact.GetActorLocation())*.01f;
        const float DeltaZM = (Contact.GetActorLocation().Z - Pawn.GetActorLocation().Z) * 0.01f;
        const bool bShowDeltaZ = FMath::Abs(DeltaZM) >= 3.f;
        const float HalfW = 114.f;
        D.Box(LabelX-HalfW,LabelY-14,HalfW*2.f,28,Alpha(Ink,.80f));
        D.Label(Contact.DisplayName,LabelX-HalfW+10.f,LabelY-2,16,Amber,EAlign::Left,106);
        if (bShowDeltaZ)
        {
            const FLinearColor ZColor = DeltaZM > 0.f ? Cyan : Amber;
            D.Label(FString::Printf(TEXT("%+d m"), FMath::RoundToInt(DeltaZM)),
                    LabelX+HalfW-60.f,LabelY-2,14,ZColor,EAlign::Right,44);
        }
        D.Label(FString::Printf(TEXT("%.0f m"),Dist),LabelX+HalfW-10.f,LabelY-2,16,Ice,EAlign::Right,52);
        D.Meter(LabelX-HalfW,LabelY+12,HalfW-2.f,4,1,Contact.CurrentShield/FMath::Max(1.f,Contact.MaxShield),Cyan,D.LockShieldTrail);
        D.Meter(LabelX+2.f,LabelY+12,HalfW-2.f,4,1,Contact.CurrentHull/FMath::Max(1.f,Contact.MaxHull),Coral,D.LockHullTrail,Amber);

        FVector2D Lead;
        if (Project(D,PC,Pawn.ComputeLeadPoint(&Contact),Lead))
        {
            const FVector2D Dir = (Lead-P).GetSafeNormal();
            const float Distance = FVector2D::Distance(P,Lead);
            if (Distance > Radius+9)
            {
                const float Step = FMath::Max(11.f,Distance/34.f);
                for (float T=Radius+5; T<Distance-14; T+=Step)
                {
                    D.Line(P+Dir*T,P+Dir*(T+Step*.52f),Alpha(Amber,.65f),1.25f);
                }
            }
            D.Arc(Lead,7.5f,0,360,Alpha(Ink,.75f),4);
            D.Arc(Lead,7.5f,0,360,Amber,1.6f);
            D.Disc(Lead,2.1f,Ice,Ice);
        }
    }

    // Batteries, drives and bays of a large hull. They only take damage once its shield is down.
    static void ShipParts(FDisplay& D, APlayerController& PC, const AAIShip& Ship)
    {
        const bool bOpen = Ship.CurrentShield <= 0.f;
        for (const FShipPart& Part : Ship.GetParts())
        {
            FVector2D P;
            if (!Project(D,PC,Ship.PartLocation(Part),P)) continue;
            if (Part.Health <= 0.f)
            {
                for (float S : {-1.f,1.f}) D.Line(P+FVector2D(-4.5,-4.5*S),P+FVector2D(4.5,4.5*S),Alpha(Coral,.55f),1.8f);
                continue;
            }
            const FLinearColor Hue = Alpha(Amber,bOpen ? .95f : .38f);
            D.Arc(P,9,-90,270,Alpha(Ink,.6f),4.2f);
            D.Arc(P,9,-90,-90+360*Part.Health,Hue,2);
            if (Part.Kind == EShipPart::Gun) { D.Line(P-FVector2D(4,0),P+FVector2D(4,0),Hue,1.6f); D.Line(P-FVector2D(0,4),P+FVector2D(0,4),Hue,1.6f); }
            else if (Part.Kind == EShipPart::Drive) Chevron(D,P-FVector2D(0,4.5),{0,-1},8.f,Hue);
            else D.Diamond(P,4.2f,Hue,1.6f);
        }
    }

    static void Incoming(FDisplay& D, const AFighterPawn& Pawn, APlayerController& PC, const FRotator& View)
    {
        struct FThreatEntry
        {
            const AFighterProjectile* Round = nullptr;
            float Dist = 19000.f;
        };
        FThreatEntry Top[3];
        int32 Count = 0;

        if (const UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(Pawn.GetWorld()))
        {
            const FVector PilotLoc = Pawn.GetActorLocation();
            for (const TWeakObjectPtr<AFighterProjectile>& WeakRound : Reg->GetHostileRounds())
            {
                const AFighterProjectile* Round = WeakRound.Get();
                if (!Round || !Round->Tracks(&Pawn)) continue;
                const float Dist = FVector::Dist(PilotLoc, Round->GetActorLocation());
                if (Dist >= 19000.f) continue;

                // Maintain sorted top-3 closest threats.
                int32 InsertAt = Count < 3 ? Count++ : -1;
                if (InsertAt < 0 && Dist < Top[2].Dist)
                {
                    InsertAt = 2;
                }
                if (InsertAt >= 0)
                {
                    Top[InsertAt] = {Round, Dist};
                    for (int32 K = InsertAt; K > 0 && Top[K].Dist < Top[K - 1].Dist; --K)
                    {
                        Swap(Top[K], Top[K - 1]);
                    }
                }
            }
        }

        FVector2D Center;
        if (Count == 0 || !Project(D,PC,Pawn.GetActorLocation(),Center)) return;
        const float Radius = Pawn.GetCameraStyle() == ECameraStyle::Tactical25D ? 62 : 92;

        for (int32 I = Count - 1; I >= 0; --I)
        {
            const AFighterProjectile* Threat = Top[I].Round;
            const bool Rocket = Threat->GetRound() == EFlightRound::Rocket;
            const float AlphaScale = I == 0 ? 1.f : 0.70f;
            const FLinearColor Hue = Alpha(Rocket ? Coral : Pink, AlphaScale);
            // A seeker can be behind the chase camera and still be closing.
            const FVector Local = View.UnrotateVector(Threat->GetActorLocation()-Pawn.GetActorLocation());
            const FVector2D Dir = FVector2D(Local.Y,-Local.Z).GetSafeNormal();
            const float Bearing = FMath::RadiansToDegrees(FMath::Atan2(Dir.Y,Dir.X));
            D.Arc(Center,Radius,Bearing-19,Bearing+19,Hue,I == 0 ? 3.f : 2.f);
            Chevron(D,Center+Dir*(Radius+15),Dir,I == 0 ? 13.f : 10.f,Hue);
        }

        const bool PrimaryRocket = Top[0].Round->GetRound() == EFlightRound::Rocket;
        const FLinearColor PrimaryHue = PrimaryRocket ? Coral : Pink;
        const float Y = FMath::Min(D.H-162.f,float(Center.Y)+Radius+36);
        D.Box(Center.X-92,Y-14,184,28,Alpha(Ink,.86f));
        const FString Banner = Count > 1
            ? FString::Printf(TEXT("%s x%d   %d m"), PrimaryRocket ? TEXT("ROCKET") : TEXT("SEEKER"),
                              Count, FMath::RoundToInt(Top[0].Dist*.01f))
            : FString::Printf(TEXT("%s    %d m"), PrimaryRocket ? TEXT("ROCKET") : TEXT("SEEKER"),
                              FMath::RoundToInt(Top[0].Dist*.01f));
        D.Title(Banner,Center.X,Y,16,PrimaryHue,EAlign::Center);
    }

    static void Reticle(FDisplay& D, const AFighterPawn& Pawn, APlayerController& PC)
    {
        FVector2D P(D.W*.5f, D.H*.5f);
        if (Pawn.HasMouseAim())
        {
            P = Pawn.GetAimCursorScreen() / D.Scale;
        }
        else
        {
            FVector2D Projected;
            if (Project(D, PC, Pawn.GetAimWorldPointForHUD(), Projected))
            {
                P.X = FMath::Clamp(Projected.X, 40.0, double(D.W) - 40.0);
                P.Y = FMath::Clamp(Projected.Y, 40.0, double(D.H) - 40.0);
            }
        }
        const float Hit = FMath::Clamp(Pawn.GetHitMarkerTimer()/.16f,0.f,1.f);
        for (float Angle : {0.f,90.f,180.f,270.f})
        {
            D.Arc(P,12,Angle-23,Angle+23,Alpha(Ink,.74f),3.6f);
            D.Arc(P,12,Angle-23,Angle+23,Ice,1.5f);
            D.Line(P+Polar(Angle,15+Pawn.ReticleBloom),P+Polar(Angle,21+Pawn.ReticleBloom),Alpha(Ink,.7f),3.8f);
            D.Line(P+Polar(Angle,15+Pawn.ReticleBloom),P+Polar(Angle,21+Pawn.ReticleBloom),Cyan,1.8f);
            // Shields answer with arcs, hulls with a cross and kills with a double cross.
            if (Hit > 0 && Pawn.bShieldMarker) D.Arc(P,19+4*(1-Hit),Angle+27,Angle+63,Alpha(Cyan,Hit),3);
            else if (Hit > 0) D.Line(P+Polar(Angle+45,10),P+Polar(Angle+45,24),Alpha(Amber,Hit),3);
            if (Pawn.GetKillMarkerTimer() > 0)
                for (float R : {13.f,26.f})
                    D.Line(P+Polar(Angle+45,R),P+Polar(Angle+45,R+9),Alpha(Amber,FMath::Min(1.f,Pawn.GetKillMarkerTimer()*5)),4);
        }
        if (Pawn.BreakMarker > 0) D.Diamond(P,16+36*(1-Pawn.BreakMarker/.34f),Alpha(Cyan,Pawn.BreakMarker/.34f),2);
        D.Disc(P,2.2f,Ice,Cyan);
        // Gun heat under the reticle. Releasing the trigger in the amber part vents it.
        if (Pawn.UsesHeat() && (Pawn.Heat > .03f || Pawn.VentFlash > 0))
        {
            constexpr float Wide = 64.f;
            const float L = P.X-Wide*.5f, T = P.Y+36, Vent = FSpaceGameConfig::Get().PlayerHeatVent;
            const bool bReady = Pawn.Heat >= Vent && !Pawn.bOverheated;
            D.Box(L-2,T-2,Wide+4,8,Alpha(Ink,.72f));
            D.Box(L+Wide*Vent,T,Wide*(1-Vent),4,Alpha(Amber,.32f));
            D.Box(L,T,Wide*Pawn.Heat,4,Pawn.bOverheated ? Coral : bReady ? Amber : Cyan);
            if (Pawn.VentFlash > 0) D.Title(TEXT("VENTED"),P.X,T+18,14,Alpha(Mint,FMath::Min(1.f,Pawn.VentFlash*4)),EAlign::Center);
            else if (Pawn.bOverheated) D.Title(TEXT("OVERHEAT"),P.X,T+18,14,Coral,EAlign::Center);
            else if (bReady) D.Label(TEXT("RELEASE"),P.X,T+18,13,Amber,EAlign::Center);
        }
        if (Pawn.GetKillMarkerTimer() > 0)
        {
            const float A = FMath::Clamp(Pawn.GetKillMarkerTimer()/.28f,0.f,1.f);
            D.Fade(D.W*.5f-146,D.H*.71f-16,146,32,Alpha(Ink,0),Alpha(Ink,A*.88f));
            D.Fade(D.W*.5f,D.H*.71f-16,146,32,Alpha(Ink,A*.88f),Alpha(Ink,0));
            D.Title(TEXT("TARGET DESTROYED"),D.W*.5f,D.H*.71f,18,Alpha(Amber,A),EAlign::Center);
        }
    }

    void DrawContacts(FDisplay& D, const AFighterPawn& Pawn, APlayerController& PC)
    {
        const float W = D.W, H = D.H;
        const FVector2D Center(W*.5f,H*.5f);
        FVector Camera;
        FRotator View;
        PC.GetPlayerViewPoint(Camera,View);

        const float Flash = FMath::Clamp(Pawn.GetDamageFlashTimer()/.22f,0.f,1.f);
        if (Flash > 0)
        {
            float LeftW = 0.65f, RightW = 0.65f, TopW = 0.65f, BottomW = 0.65f;
            const FVector HitDir = Pawn.GetLastDamageDirection();
            if (!HitDir.IsNearlyZero())
            {
                const FVector Local = View.UnrotateVector(HitDir);
                const FVector2D ScreenDir = FVector2D(Local.Y, -Local.Z).GetSafeNormal();
                LeftW   = FMath::Lerp(0.28f, 1.15f, FMath::Clamp(-ScreenDir.X, 0.f, 1.f));
                RightW  = FMath::Lerp(0.28f, 1.15f, FMath::Clamp( ScreenDir.X, 0.f, 1.f));
                TopW    = FMath::Lerp(0.28f, 1.15f, FMath::Clamp(-ScreenDir.Y, 0.f, 1.f));
                BottomW = FMath::Lerp(0.28f, 1.15f, FMath::Clamp( ScreenDir.Y, 0.f, 1.f));
            }
            const FLinearColor Cold = Alpha(Coral,0.f);
            D.Fade(0,0,108,H,Alpha(Coral,Flash*.46f*LeftW),Cold);
            D.Fade(W-108,0,108,H,Cold,Alpha(Coral,Flash*.46f*RightW));
            D.Quad({0,0},{0,72},{W,72},{W,0},Alpha(Coral,Flash*.46f*TopW),Cold);
            D.Quad({0,H},{0,H-72},{W,H-72},{W,H},Alpha(Coral,Flash*.46f*BottomW),Cold);
        }
        // A slow pulse along the edges while the hull is critical.
        const float Danger = FMath::Clamp(1.f-Pawn.CurrentHull/FMath::Max(1.f,Pawn.MaxHull*.3f),0.f,1.f);
        if (Danger > 0)
        {
            const float Beat = FMath::Pow(.5f+.5f*FMath::Sin(Pawn.GetWorld()->GetTimeSeconds()*7.f),3.f);
            const FLinearColor Warm = Alpha(Coral,(.10f+.20f*Beat)*(.5f+.5f*Danger)), Cold = Alpha(Coral,0.f);
            D.Fade(0,0,150,H,Warm,Cold);
            D.Fade(W-150,0,150,H,Cold,Warm);
        }
        // Mark the point directly below or above the pilot in tactical view.
        const bool bTactical = Pawn.GetCameraStyle() == ECameraStyle::Tactical25D;
        const FVector Pilot = Pawn.GetActorLocation();
        FVector2D Level, Ship;
        if (bTactical && FMath::Abs(Pilot.Z) > 400.
            && Project(D,PC,Pilot,Ship) && Project(D,PC,FVector(Pilot.X,Pilot.Y,0.),Level))
        {
            const float Distance = FVector2D::Distance(Ship,Level);
            const float Visibility = FMath::Clamp((Distance-12.f)/24.f,0.f,1.f);
            const FLinearColor Hue = Alpha(Pilot.Z > 0 ? Cyan : Amber,.85f*Visibility);
            const FVector2D Axis = (Level-Ship).GetSafeNormal();
            for (float T=19.f; T<Distance-9.f; T+=7.f)
                D.Line(Ship+Axis*T,Ship+Axis*(T+3.f),Hue,1.5f);
            D.Arc(Level,7,0,360,Alpha(Ink,.8f*Visibility),4);
            D.Arc(Level,7,0,360,Hue,1.5f);
            D.Line(Level-FVector2D(14,0),Level+FVector2D(14,0),Hue,1.3f);
        }
        const FVector Right = FRotationMatrix(View).GetUnitAxis(EAxis::Y);
        struct FEdge
        {
            FVector2D Dir;
            int32 Count = 0;
            bool Locked = false;
        };
        FEdge Edges[36]{};
        struct FBar { const AAIShip* Actor; FVector2D Pos; float Distance; };
        TArray<FBar,TInlineAllocator<64>> Bars;
        auto Bar = [&](const FBar& Item, float Width, float Fade)
        {
            const float X = Item.Pos.X-Width*.5f, Y = Item.Pos.Y;
            const auto* S = Item.Actor;
            D.Box(X-1,Y-1,Width+2,8,Alpha(Ink,.72f*Fade));
            D.Meter(X,Y,Width,2.5f,1,S->CurrentShield/FMath::Max(1.f,S->MaxShield),Alpha(Cyan,Fade));
            D.Meter(X,Y+3.5f,Width,2.5f,1,S->CurrentHull/FMath::Max(1.f,S->MaxHull),
                    Alpha(S->Faction == Pawn.GetFaction() ? Mint : Coral,Fade));
        };
        if (const UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(Pawn.GetWorld()))
        {
            // In a fleet battle, mark only the allies that matter.
            const bool bCrowded = Reg->GetFactionShips(Pawn.GetFaction()).Num() > 20;
            for (const TWeakObjectPtr<AAIShip>& WeakShip : Reg->GetAllShips())
            {
                const AAIShip* S = WeakShip.Get();
                if (!S || S->bDestroyed || S->bArriving || S->bEscaped || S->bCutsceneShip) continue;
                const bool Enemy = S->Faction != Pawn.GetFaction();
                const bool Locked = S == Pawn.GetLockedTarget();
                const FVector World = S->GetActorLocation();
                FVector2D P;
                const bool Visible = Project(D,PC,World,P) && P.X > 26 && P.X < W-26 && P.Y > 26 && P.Y < H-26;
                if (Visible)
                {
                    FVector2D Extent;
                    const float Radius = Project(D,PC,World+Right*(S->GetShipLengthCm()*.53),Extent)
                        ? FMath::Clamp(float(FVector2D::Distance(P,Extent))+6.f,16.f,98.f) : 25.f;
                    FVector2D Source;
                    if (S->ShelterTime > 0.f && S->Shelter.IsValid() && Project(D,PC,S->Shelter->GetActorLocation(),Source))
                        D.Line(Source,P,Alpha(Gold,.38f),1.4f);
                    if (bTactical && (Locked || S->ShipKey == TEXT("twinboom")))
                    {
                        const FLinearColor StemHue = Locked ? Amber : Coral;
                        ElevationStem(D, PC, World, P, StemHue, Locked ? 0.65f : 0.45f);
                    }
                    if (Locked)
                    {
                        ShipParts(D,PC,*S);
                        TargetLock(D,Pawn,PC,*S,P,FMath::Max(23.f,Radius));
                    }
                    else
                    {
                        const FVector2D Mark = P-FVector2D(0,Radius+6.f);
                        const float Distance = FVector::Dist(Pilot, World);
                        const bool Far = Distance > 45000 && S->GetShipLengthCm() <= 4000;
                        if (S->bAce) D.Title(TEXT("ROOK"),Mark.X,Mark.Y-16,14,Violet,EAlign::Center);
                        const bool bElite = S->Elite != EElite::None;
                        if (bElite) D.Title(FString(S->EliteName()).ToUpper(),Mark.X,Mark.Y-16,13,Gold,EAlign::Center);
                        if (Enemy) Chevron(D,Mark,{0,1},Far ? 5.5f : 8.f,Alpha(S->bAce ? Violet : bElite ? Gold : Coral,Far ? .62f : 1.f));
                        else if (!bCrowded || S->bIsTransport || S->bIsCarrier || S->IsStationary() || S->CurrentHull < S->MaxHull*.6f)
                            D.Diamond(Mark,4.2f,Cyan,1.6f);

                        // Compact micro shield/hull bar on damaged or key/capital ships.
                        const bool bDamaged = (S->CurrentShield + S->CurrentHull) < (S->MaxShield + S->MaxHull - 0.5f);
                        // The director also marks every returning veteran as an allied objective.
                        // Only mission escorts and high-value hulls bypass the fighter bar budget.
                        const bool Key = S->bAce || bElite || S->bIsTransport || S->bIsCarrier || S->IsStationary() ||
                            S->bIsBossOutpost || S->GetShipLengthCm() > 4000.f ||
                            (S->bIsAlliedObjective && S->Behavior == EAIBehavior::EscortToJump);
                        const FBar Item{S,P+FVector2D(0,Radius+4),Distance};
                        if (Key) Bar(Item,44.f,1.f);
                        else if (bDamaged && Distance < 42000) Bars.Add(Item);
                    }
                }
                else if (Enemy || Locked)
                {
                    const FVector Local = View.UnrotateVector(World-Camera);
                    FVector2D Dir(Local.Y,-Local.Z);
                    if (!Dir.Normalize()) Dir = FVector2D(0,1);
                    const float Angle = FMath::RadiansToDegrees(FMath::Atan2(Dir.Y,Dir.X));
                    FEdge& Edge = Edges[FMath::RoundToInt((Angle+180.f)/10.f)%36];
                    if (!Edge.Count || Locked) Edge.Dir = Dir;
                    Edge.Count++;
                    Edge.Locked |= Locked;
                }
            }
            Bars.Sort([](const FBar& A, const FBar& B){ return A.Distance < B.Distance; });
            for (int32 I=0; I<FMath::Min(8,Bars.Num()); ++I)
                Bar(Bars[I],34.f,1.f-FMath::SmoothStep(30000.f,42000.f,Bars[I].Distance));
            for (const auto& Ref : Reg->GetPowerups())
            {
                if (!Ref.IsValid()) continue;
                const FVector Loc = Ref->GetActorLocation();
                FVector2D P,A,B;
                if (!Project(D,PC,Loc,P) || P.X<20 || P.Y<30 || P.X>W-20 || P.Y>H-20) continue;
                const auto Hue = ASpacePowerup::ColorForType(Ref->PowerupType);
                if (FMath::Abs(Pilot.Z)>900 && Project(D,PC,FVector(Loc.X,Loc.Y,-2200),A) &&
                    Project(D,PC,FVector(Loc.X,Loc.Y,2200),B)) D.Line(A,B,Alpha(Hue,.62f),1.6f);
                if (FVector::Dist2D(Pilot,Loc)>38000) continue;
                static const TCHAR* Labels[] = {TEXT("SHIELD"),TEXT("BEAM"),TEXT("ION"),TEXT("ROCKET"),TEXT("2X FIRE")};
                D.Box(P.X-32,P.Y-32,64,16,Alpha(Ink,.76f));
                D.Label(Labels[int32(Ref->PowerupType)],P.X,P.Y-24,13,Hue,EAlign::Center);
            }
        }
        for (TActorIterator<ASpaceMine> It(Pawn.GetWorld()); It; ++It)
        {
            const double Gap = FVector::Dist(Pilot,It->GetActorLocation());
            FVector2D P;
            if (Gap > 17000. || !Project(D,PC,It->GetActorLocation(),P) || P.X<20 || P.Y<30 || P.X>W-20 || P.Y>H-20) continue;
            const float Near = 1.f-FMath::SmoothStep(8000.f,17000.f,float(Gap));
            const float Size = It->IsArmed() ? 26.f+5.f*FMath::Sin(Pawn.GetWorld()->GetTimeSeconds()*40.f) : 24.f;
            for (float Angle : {45.f,135.f,225.f,315.f}) D.Arc(P,Size,Angle-20,Angle+20,Alpha(Coral,.85f*Near),It->IsArmed() ? 3.f : 1.6f);
            if (Near > .5f) D.Label(It->IsArmed() ? TEXT("ARMED") : TEXT("MINE"),P.X,P.Y-Size-10,13,Alpha(Coral,Near),EAlign::Center);
        }
        if (Hazards::InStorm(Pawn.GetWorld(),Pilot))
        {
            const FLinearColor Ion(.45f,.62f,1.f);
            const float Beat = .72f+.28f*FMath::Sin(Pawn.GetWorld()->GetTimeSeconds()*6.f);
            D.Box(W*.5f-168,H*.25f-16,336,32,Alpha(Ink,.8f));
            D.Title(TEXT("ION STORM   /   SHIELDS OFFLINE"),W*.5f,H*.25f,17,Alpha(Ion,Beat),EAlign::Center);
            D.Fade(0,0,90,H,Alpha(Ion,.20f*Beat),Alpha(Ion,0));
            D.Fade(W-90,0,90,H,Alpha(Ion,0),Alpha(Ion,.20f*Beat));
        }
        for (const FEdge& Edge : Edges)
        {
            if (!Edge.Count) continue;
            const FVector2D V = Edge.Dir;
            const double T = FMath::Min((Center.X-19)/FMath::Max(.001,FMath::Abs(V.X)),
                                        (Center.Y-16)/FMath::Max(.001,FMath::Abs(V.Y)));
            const FVector2D P = Center+V*T;
            const FLinearColor Hue = Edge.Locked ? Amber : Coral;
            Chevron(D,P,V,Edge.Locked ? 17.f : 12.f,Hue);
            if (Edge.Count > 1 || Edge.Locked) Chevron(D,P-V*9,V,10,Hue);
        }
        Incoming(D,Pawn,PC,View);
        Reticle(D,Pawn,PC);
    }

    void DrawFloats(FDisplay& D, APlayerController& PC, const AMissionOneDirector& Mission)
    {
        const float Now = PC.GetWorld()->GetTimeSeconds();
        for (const auto& Item : Mission.GetFloats())
        {
            const float T = (Now-Item.Born)/AMissionOneDirector::FFloatText::Life;
            FVector2D P;
            if (T < 0 || T >= 1 || !Project(D,PC,Item.Where,P)) continue;
            const float Pop = 1.f+.35f*FMath::Max(0.f,1.f-T*9.f);
            D.Title(Item.Text,P.X,P.Y-22-34*FMath::Sqrt(T),18*Pop,Alpha(Item.Hue,FMath::Min(1.f,(1-T)*2.6f)),EAlign::Center);
        }
    }

    // Point at each marked goal, on screen or along the edge of it.
    void DrawGoalMarkers(FDisplay& D, const AFighterPawn& Pawn, APlayerController& PC, const AMissionOneDirector& Mission)
    {
        if (const FString Warning = Mission.GetBossWarning(); !Warning.IsEmpty())
        {
            const float Beat = .84f+.16f*FMath::Sin(Pawn.GetWorld()->GetTimeSeconds()*16.f);
            D.Box(D.W*.5f-190,D.H*.30f-18,380,36,Alpha(Ink,.84f));
            D.Box(D.W*.5f-190,D.H*.30f-18,4,36,Coral);
            D.Title(Warning,D.W*.5f,D.H*.30f,19,Alpha(Coral,Beat),EAlign::Center);
        }
        FVector Camera;
        FRotator View;
        PC.GetPlayerViewPoint(Camera,View);
        const FVector2D Center(D.W*.5f,D.H*.5f);
        const FVector2D Reach(Center.X-64,Center.Y-150); // Clear of the panels along the bottom.
        for (const FMissionGoal& Goal : Mission.GetGoals())
        {
            if (!Goal.bMark || Goal.State != EGoalState::Active) continue;
            const AAIShip* Ship = Goal.Ship.Get();
            if (Ship && (Ship->bDestroyed || Ship->bArriving)) continue;
            const FVector World = Ship ? Ship->GetActorLocation() : Goal.Where;
            const FLinearColor Hue = Goal.bBonus ? Cyan : Amber;
            const FString Range = FString::Printf(TEXT("%.0f m"),FVector::Dist(Pawn.GetActorLocation(),World)*.01f);
            FVector2D P;
            const bool Ahead = FVector::DotProduct(World-Camera,View.Vector()) > 0;
            if (Ahead && Project(D,PC,World,P) && FMath::Abs(P.X-Center.X) < Reach.X && FMath::Abs(P.Y-Center.Y) < Reach.Y)
            {
                if (Ship && Ship == Pawn.GetLockedTarget()) continue; // The lock already frames it.
                D.Diamond(P,15,Alpha(Ink,.8f),4.5f);
                D.Diamond(P,15,Hue,2.f);
                D.Label(Range,P.X+23,P.Y,15,Hue);
                continue;
            }
            const FVector Local = View.UnrotateVector(World-Camera);
            FVector2D Dir(Local.Y,-Local.Z);
            if (!Dir.Normalize()) Dir = FVector2D(0,1);
            const double T = FMath::Min(Reach.X/FMath::Max(.001,FMath::Abs(Dir.X)),Reach.Y/FMath::Max(.001,FMath::Abs(Dir.Y)));
            P = Center+Dir*T;
            if (P.X < 500 && P.Y < 330) P = P.Y > 190 && Dir.X < -.9 ? FVector2D(P.X,350) : FVector2D(500,P.Y); // Beside the objective list.
            D.Diamond(P,11,Hue,2.f);
            Chevron(D,P+Dir*25,Dir,11.f,Hue);
            D.Label(Range,P.X,P.Y+(Dir.Y > .5 ? -24 : 24),15,Hue,EAlign::Center);
        }
    }
}
