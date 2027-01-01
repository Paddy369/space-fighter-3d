#pragma once

#include "Components/PrimitiveComponent.h"
#include "ShipCatalog.h"

class UStaticMeshComponent;

namespace FlightCombat
{
    constexpr float TwinLaserSpeed = 24000.f;
    void FireTwinLaser(UStaticMeshComponent& Hull, FVector Aim, float Damage, bool bPilot);

    // Object channels registered in DefaultEngine.ini. Filter before projectile movement stops.
    inline ECollisionChannel HullChannel(EShipFaction Faction)
    {
        return Faction == EShipFaction::Katuri ? ECC_GameTraceChannel1 : ECC_GameTraceChannel2;
    }

    inline ECollisionChannel PlayerRoundChannel()
    {
        return ECC_GameTraceChannel3;
    }

    inline ECollisionChannel HostileRoundChannel()
    {
        return ECC_GameTraceChannel4;
    }

    // Configure symmetric hull-vs-round collision responses matching RS2 C1/C2 exclusions.
    inline void ConfigureHullCollision(UPrimitiveComponent* Hull, EShipFaction Faction)
    {
        if (!Hull) return;
        Hull->SetCollisionObjectType(HullChannel(Faction));
        const bool bKaturi = (Faction == EShipFaction::Katuri);
        Hull->SetCollisionResponseToChannel(PlayerRoundChannel(), bKaturi ? ECR_Ignore : ECR_Block);
        Hull->SetCollisionResponseToChannel(HostileRoundChannel(), bKaturi ? ECR_Block : ECR_Ignore);
    }

    // Full intercept used for player HUD lead reticle.
    inline FVector Intercept(const FVector& Origin, const FVector& Target, const FVector& Velocity, float Speed)
    {
        // Solve |Offset + Velocity * t| = Speed * t on the combat plane.
        const FVector Offset = Target - Origin;
        const double A = Speed * Speed - Velocity.SizeSquared2D();
        const double B = Offset.X * Velocity.X + Offset.Y * Velocity.Y;
        const double C = Offset.SizeSquared2D();
        const double T = A > 0.0 ? (B + FMath::Sqrt(B * B + A * C)) / A : 0.0;
        return FVector(Target.X + Velocity.X * T, Target.Y + Velocity.Y * T, 0.0);
    }

    // RS2 straight-shot lead (Grades 1 and 3): 80% of the earliest positive intercept time
    // when scaled result exceeds one 25 Hz reference tick (0.04s), otherwise direct aim.
    inline FVector InterceptStraightRS2(const FVector& Origin, const FVector& Target, const FVector& Velocity, float Speed)
    {
        const FVector Offset(Target.X - Origin.X, Target.Y - Origin.Y, 0.0);
        const double A = Velocity.SizeSquared2D() - static_cast<double>(Speed) * static_cast<double>(Speed);
        const double B = 2.0 * (Offset.X * Velocity.X + Offset.Y * Velocity.Y);
        const double C = Offset.SizeSquared2D();

        double BestT = -1.0;
        if (FMath::Abs(A) < 1e-4)
        {
            if (B < -1e-4)
            {
                BestT = -C / B;
            }
        }
        else
        {
            const double Disc = B * B - 4.0 * A * C;
            if (Disc >= 0.0)
            {
                const double SqrtDisc = FMath::Sqrt(Disc);
                const double T1 = (-B - SqrtDisc) / (2.0 * A);
                const double T2 = (-B + SqrtDisc) / (2.0 * A);
                if (T1 > 0.0 && T2 > 0.0)
                {
                    BestT = FMath::Min(T1, T2);
                }
                else if (T1 > 0.0)
                {
                    BestT = T1;
                }
                else if (T2 > 0.0)
                {
                    BestT = T2;
                }
            }
        }

        const double ScaledT = BestT > 0.0 ? BestT * 0.8 : 0.0;
        if (ScaledT > 0.04)
        {
            return FVector(Target.X + Velocity.X * ScaledT, Target.Y + Velocity.Y * ScaledT, 0.0);
        }
        return FVector(Target.X, Target.Y, 0.0);
    }

    // Continuous 2D swept test for two moving discs crossing within one frame (prevents 30/60/120 FPS tunneling).
    inline bool SegmentsCross2D(const FVector& A0, const FVector& A1,
                                const FVector& B0, const FVector& B1,
                                float CombinedRadius, FVector& OutImpact)
    {
        const FVector2D RelP(A0.X - B0.X, A0.Y - B0.Y);
        const FVector2D RelV((A1.X - A0.X) - (B1.X - B0.X), (A1.Y - A0.Y) - (B1.Y - B0.Y));
        const float VelSq = RelV.SizeSquared();
        const float T = VelSq > 1e-4f ? FMath::Clamp(-FVector2D::DotProduct(RelP, RelV) / VelSq, 0.f, 1.f) : 0.f;
        const FVector2D Closest = RelP + RelV * T;
        if (Closest.SizeSquared() <= CombinedRadius * CombinedRadius)
        {
            const FVector PA = FMath::Lerp(A0, A1, T);
            const FVector PB = FMath::Lerp(B0, B1, T);
            OutImpact = (PA + PB) * 0.5f;
            OutImpact.Z = 0.f;
            return true;
        }
        return false;
    }
}
