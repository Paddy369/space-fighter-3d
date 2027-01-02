#include "SpaceEnvironment.h"

#include "Async/ParallelFor.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "FighterPawn.h"
#include "Kismet/GameplayStatics.h"
#include "ProceduralMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "RockShape.h"

FVector FRockShape::Surface(const FVector& P) const
{
    const FVector N = P.GetSafeNormal();
    double Shape = .42 * FMath::PerlinNoise3D(N*1.35+Seed);
    if (bNear) // Broad planes that meet in worn ridges.
        Shape += .15 * (.45 - FMath::Abs(FMath::PerlinNoise3D(N*2.6+Seed))) + .03 * FMath::PerlinNoise3D(N*6.+Seed) + .008 * FMath::PerlinNoise3D(N*19.+Seed);
    else
        Shape += .18 * FMath::PerlinNoise3D(N*3.7+Seed) + .065 * FMath::PerlinNoise3D(N*8.3+Seed);
    for (const FPit& Pit : Pits)
    {
        const double R = FVector::Dist(N, Pit.Where) * Pit.Tightness, Size = 2.45 / Pit.Tightness;
        if (R < 2.) Shape += Size * (-.19 * FMath::Max(0., 1.-R*R) + .065 * FMath::Exp((bNear ? -22. : -55.)*FMath::Square(R-1.)));
    }
    return N * (1. + Shape);
}

// Appends to one shared mesh, so a cluster of rocks costs a single draw call.
void FRockShape::Append(TArray<FVector>& Vertices, TArray<FVector>& Normals, TArray<int32>& Indices,
                        int32 Steps, const FVector& Offset, const FVector& Scale) const
{
    const FVector InvScale(1. / FMath::Max(1., Scale.X), 1. / FMath::Max(1., Scale.Y), 1. / FMath::Max(1., Scale.Z));
    for (const FVector& Face : {FVector::UpVector, FVector::DownVector, FVector::RightVector,
                                FVector::LeftVector, FVector::ForwardVector, FVector::BackwardVector})
    {
        FVector U, V;
        Face.FindBestAxisVectors(U,V);
        V = FVector::CrossProduct(Face,U);
        const int32 First = Vertices.AddUninitialized((Steps+1)*(Steps+1));
        Normals.AddUninitialized((Steps+1)*(Steps+1));
        const double Reach = FMath::Min(.04, 1./Steps);
        ParallelFor(Steps+1, [&](int32 J)
        {
            for (int32 I=0; I<=Steps; ++I)
            {
                const FVector P = Face + U*(2.*I/Steps-1.) + V*(2.*J/Steps-1.);
                const FVector DU = Surface(P+Reach*U) - Surface(P-Reach*U);
                const FVector DV = Surface(P+Reach*V) - Surface(P-Reach*V);
                const int32 A = First + J*(Steps+1) + I;
                Normals[A] = (FVector::CrossProduct(DU,DV) * InvScale).GetSafeNormal();
                Vertices[A] = Surface(P) * Scale + Offset;
            }
        }, Steps < 20);
        for (int32 J=0; J<Steps; ++J)
            for (int32 I=0; I<Steps; ++I)
            {
                const int32 A = First + J*(Steps+1) + I, B = A + Steps + 1;
                Indices.Append({A,B,A+1, A+1,B,B+1});
            }
    }
}

namespace
{
    // Tile around the viewer without dragging the field along with the camera.
    double Wrap(double X, double Width)
    {
        return X - Width * FMath::FloorToDouble(X / Width + .5);
    }
}

void ASpaceEnvironment::BuildDebris()
{
    FRandomStream Random(785314);
    auto* Rock = LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Materials/M_Asteroid.M_Asteroid"));
    auto* Deep = Rock ? UMaterialInstanceDynamic::Create(Rock,this) : nullptr;
    if (Deep) Deep->SetScalarParameterValue(TEXT("DepthFade"),1.f);
    // Fixed belt around the arena. Wrapping rocks around the pilot made them blink in and out.
    constexpr int32 Side = 10;
    constexpr double Cell = 34000.;
    for (int32 I=0; I<Side*Side; ++I)
    {
        const bool bNear = I%5 < 3;
        const FVector Centre((I/Side-(Side-1)*.5)*Cell + Random.FRandRange(-10000,10000),
                             (I%Side-(Side-1)*.5)*Cell + Random.FRandRange(-10000,10000),
                             bNear ? Random.FRandRange(-15000,-9000) : Random.FRandRange(-32000,-21000));
        const FVector Drift(Random.FRandRange(-340,120),Random.FRandRange(240,680),0);
        const float Size = Random.FRandRange(850,2160)*(bNear ? 1.f : 1.4f);

        // Batch all 5 rocks of each asteroid cluster into a single procedural mesh component.
        auto* Cluster = NewObject<UProceduralMeshComponent>(this);
        Cluster->SetupAttachment(Root);
        Cluster->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Cluster->SetGenerateOverlapEvents(false);
        Cluster->SetCastShadow(false);
        Cluster->SetMaterial(0,bNear ? Rock : Deep);

        TArray<FVector> Vertices, Normals;
        TArray<int32> Indices;
        for (int32 J=0; J<5; ++J)
        {
            const float Radius = Size * (J == 0 ? 1.f : Random.FRandRange(.09f,.38f));
            const FVector Scale = FVector(1.,Random.FRandRange(.56,.92),Random.FRandRange(.55,.88)) * Radius;
            const FVector Offset = J == 0 ? FVector::ZeroVector :
                FVector(Random.FRandRange(-2200,2200), (J%2 ? 1 : -1)*(Size+J*1050), Random.FRandRange(-1200,1200));
            FRockShape(Random).Append(Vertices, Normals, Indices, J == 0 ? 11 : 4, Offset, Scale);
        }
        Cluster->CreateMeshSection(0,Vertices,Indices,Normals,{},TArray<FColor>(),{},false);
        Cluster->RegisterComponent();
        Rocks.Add(Cluster);
        Belt.Add({Centre, Drift, Random.VRand(), static_cast<float>(Random.FRandRange(.06f,.23f))});
    }

    for (int32 I=0; I<720; ++I)
        DustSeeds.Emplace(Random.FRandRange(-32000,32000), Random.FRandRange(-32000,32000),
                          Random.FRandRange(-14500,14500));
    DustTransforms.Init(FTransform::Identity,DustSeeds.Num());
    Dust->AddInstances(DustTransforms,false,true,false);
}

void ASpaceEnvironment::UpdateDebris(float Dt, const APlayerCameraManager& Eye)
{
    const auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(this,0));
    if (!Pilot) return;
    DebrisTime += Dt;
    const FVector Origin = Pilot->GetActorLocation();
    const FVector Parallax(Wrap(Origin.X*.08,180000),Wrap(Origin.Y*.08,180000),0);
    if (StarLayers.IsValidIndex(2)) StarLayers[2]->SetRelativeLocation(-Parallax);
    for (int32 I=0; I<Wisps.Num(); ++I)
        Wisps[I]->SetWorldLocation(FVector(Origin.X+Wrap((I-1)*52000.-Parallax.X*2+DebrisTime*85,180000),
            Origin.Y+Wrap((1-I)*31000.-Parallax.Y*2,180000),-28000.-13000*I));
    if (GrainsMID) GrainsMID->SetVectorParameterValue(TEXT("StarColor"), GrainColor*(Pilot->IsBoosting() ? 1.45f : 1.f));
    const float Bearing = 37.f * Sector;
    for (int32 I=0; I<Belt.Num(); ++I)
    {
        const FRock& Piece = Belt[I];
        // Sway around a fixed anchor so a long battle never empties the field.
        constexpr double Reach = 6000.;
        const double Sway = Reach * FMath::Sin(I*1.7 + DebrisTime*Piece.Drift.Size()/Reach);
        FVector P = (Piece.Centre + Piece.Drift.GetSafeNormal()*Sway).RotateAngleAxis(Bearing,FVector::UpVector);
        // Slide around the planet and moon instead of sinking into them.
        for (const UStaticMeshComponent* Globe : {PlanetMesh.Get(), MoonMesh.Get()})
        {
            if (!Globe->IsVisible()) continue;
            const FVector Offset = P - Globe->GetComponentLocation();
            const double Clear = Globe->GetComponentScale().X*50. + 5000.;
            const double Needed = FMath::Sqrt(FMath::Max(0.,Clear*Clear - Offset.Z*Offset.Z));
            const double Flat = Offset.Size2D();
            if (Flat < Needed) P += (Flat > 1. ? Offset.GetSafeNormal2D() : FVector::ForwardVector) * (Needed-Flat);
        }
        const FQuat Rotation(Piece.Spin, I*2.4 + DebrisTime*Piece.SpinRate);
        Rocks[I]->SetWorldLocationAndRotation(P,Rotation);
    }

    // Ice grains in a much closer volume. Stretch along projected travel
    // during a burn and taper the near edge before it passes the camera.
    const FVector View = Eye.GetCameraLocation();
    const FVector Travel = Pilot->GetVelocityVector();
    const FVector Drift = FVector(90.,-135.,0.).RotateAngleAxis(Bearing,FVector::UpVector);
    const FVector Along = Travel.IsNearlyZero() ? Drift : Travel;
    const double Stretch = 1. + FMath::Min(6.5,Travel.Size()*.00052)+(Pilot->IsBoosting() ? 6.5 : 0.);
    for (int32 I=0; I<DustSeeds.Num(); ++I)
    {
        const FVector D = DustSeeds[I] + Drift*DebrisTime - Origin;
        const FVector Local(Wrap(D.X,64000.),Wrap(D.Y,64000.),0.);
        const FVector P = FVector(Origin.X,Origin.Y,DustSeeds[I].Z) + Local;
        const FVector ToEye = View - P;
        const double Depth = ToEye.Size();
        const double Fade = FMath::Clamp((Depth-1200.)/3700.,0.,1.) *
                            FMath::Clamp((32000.-Local.GetAbsMax())/4000.,0.,1.);
        const double Span = (.95 + (I%9)*.22) * Fade * FMath::Min(1.,Depth/15500.);
        const FQuat Facing = FRotationMatrix::MakeFromZX(ToEye,Along).ToQuat();
        DustTransforms[I] = FTransform(Facing,P,FVector(Span*Stretch,Span,1.));
    }
    Dust->BatchUpdateInstancesTransforms(0,DustTransforms,true,true,true);
}
