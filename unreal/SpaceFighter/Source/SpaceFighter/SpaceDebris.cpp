#include "SpaceEnvironment.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "FighterPawn.h"
#include "Kismet/GameplayStatics.h"
#include "ProceduralMeshComponent.h"

namespace
{
    // Project the six faces of a cube onto one noisy radial surface. Sampling
    // in 3D keeps both the silhouette and the normals continuous at the seams.
    void CarveRock(UProceduralMeshComponent& Rock, FRandomStream& Random, int32 Steps)
    {
        const FVector Seed = Random.VRand() * 157.;
        const FVector Pit = Random.VRand();
        auto Surface = [&](FVector P)
        {
            const FVector N = P.GetSafeNormal();
            const double R = FVector::Dist(N, Pit) * 2.45;
            const double Bowl = -.19 * FMath::Max(0., 1.-R*R) + .065 * FMath::Exp(-55.*FMath::Square(R-1.));
            const double Shape = .42 * FMath::PerlinNoise3D(N*1.35+Seed)
                               + .18 * FMath::PerlinNoise3D(N*3.7+Seed)
                               + .065 * FMath::PerlinNoise3D(N*8.3+Seed);
            return N * (1. + Shape + Bowl);
        };
        TArray<FVector> Vertices, Normals;
        TArray<int32> Indices;
        for (const FVector& Face : {FVector::UpVector, FVector::DownVector, FVector::RightVector,
                                    FVector::LeftVector, FVector::ForwardVector, FVector::BackwardVector})
        {
            FVector U, V;
            Face.FindBestAxisVectors(U,V);
            V = FVector::CrossProduct(Face,U);
            for (int32 J=0; J<=Steps; ++J)
            {
                for (int32 I=0; I<=Steps; ++I)
                {
                    const FVector P = Face + U*(2.*I/Steps-1.) + V*(2.*J/Steps-1.);
                    const FVector DU = Surface(P+.04*U) - Surface(P-.04*U);
                    const FVector DV = Surface(P+.04*V) - Surface(P-.04*V);
                    Normals.Add(FVector::CrossProduct(DU,DV).GetSafeNormal());
                    const int32 A = Vertices.Add(Surface(P));
                    if (I == Steps || J == Steps) continue;
                    const int32 B = A + Steps + 1;
                    Indices.Append({A,B,A+1, A+1,B,B+1});
                }
            }
        }
        Rock.CreateMeshSection(0,Vertices,Indices,Normals,{},TArray<FColor>(),{},false);
    }

    // Tile around the viewer without dragging the field along with the camera.
    double Wrap(double X, double Width)
    {
        return X - Width * FMath::FloorToDouble(X / Width + .5);
    }
}

void ASpaceEnvironment::BuildDebris()
{
    FRandomStream Random(785314);
    for (int32 I=0; I<20; ++I)
    {
        const FVector Centre((I/5-1.5)*30000. + Random.FRandRange(-9000,9000),
                             (I%5-2)*24000. + Random.FRandRange(-7200,7200),
                             Random.FRandRange(-17100,-9600));
        const FVector Drift(Random.FRandRange(-340,120),Random.FRandRange(240,680),0);
        const float Size = Random.FRandRange(850,2160);
        for (int32 J=0; J<5; ++J)
        {
            auto* Rock = NewObject<UProceduralMeshComponent>(this);
            Rock->SetupAttachment(Root);
            Rock->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Rock->SetGenerateOverlapEvents(false);
            Rock->SetCastShadow(false);
            Rock->SetMaterial(0,MoonMesh->GetMaterial(0));
            CarveRock(*Rock,Random,J == 0 ? 13 : 5);
            const float Radius = Size * (J == 0 ? 1.f : Random.FRandRange(.09f,.38f));
            Rock->SetWorldScale3D(FVector(1.,Random.FRandRange(.56,.92),Random.FRandRange(.55,.88))*Radius);
            Rock->RegisterComponent();
            Rocks.Add(Rock);
            const FVector Offset = J == 0 ? FVector::ZeroVector :
                FVector(Random.FRandRange(-2200,2200), (J%2 ? 1 : -1)*(Size+J*1050), Random.FRandRange(-1200,1200));
            Belt.Add({Centre, Offset, Drift, Random.VRand(), static_cast<float>(Random.FRandRange(.06f,.23f))});
        }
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
    const float Bearing = 37.f * Sector;
    for (int32 I=0; I<Belt.Num(); ++I)
    {
        const FRock& Piece = Belt[I];
        FVector P = (Piece.Centre + Piece.Drift*DebrisTime).RotateAngleAxis(Bearing,FVector::UpVector);
        P.X = Origin.X + Wrap(P.X-Origin.X,120000.);
        P.Y = Origin.Y + Wrap(P.Y-Origin.Y,120000.);
        const FQuat Rotation(Piece.Spin, I*2.4 + DebrisTime*Piece.SpinRate);
        Rocks[I]->SetWorldLocationAndRotation(P+Piece.Offset,Rotation);
    }

    // Ice grains in a much closer volume. Stretch along projected travel
    // during a burn and taper the near edge before it passes the camera.
    const FVector View = Eye.GetCameraLocation();
    const FVector Travel = Pilot->GetVelocityVector();
    const FVector Drift = FVector(90.,-135.,0.).RotateAngleAxis(Bearing,FVector::UpVector);
    const FVector Along = Travel.IsNearlyZero() ? Drift : Travel;
    const double Stretch = 1. + FMath::Min(6.,Travel.Size()*.00048);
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
