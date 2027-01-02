#pragma once

#include "Components/PrimitiveComponent.h"
#include "ShipCatalog.h"

class UStaticMeshComponent;

namespace FlightCombat
{
    constexpr float PilotAltitude = 4500.f;
    constexpr float FormationAltitude = 3000.f;

    float GetPilotAltitude();
    float GetPilotClimbRate();
    bool GetAutoReturnToPlane();
    float GetFormationAltitude();
    float GetTwinLaserDuration();
    float GetTwinLaserCycle();
    float GetTwinLaserRange();

    // Integrate the exponential exactly so identical inputs coast the same distance at 30 and 60 Hz.
    inline float StepAltitude(float Height, float& Velocity, float Direction, float Dt)
    {
        const float Limit = GetPilotAltitude();
        if (!Direction && GetAutoReturnToPlane())
        {
            const float Next = Height * FMath::Exp(-2.15f * Dt);
            Velocity = (Next - Height) / FMath::Max(.001f, Dt);
            if (FMath::Abs(Next) < 10.f) { Velocity = 0; return 0; }
            return Next;
        }
        const float Goal = Direction * GetPilotClimbRate();
        const float Rate = Direction ? 12.f : 11.5f;
        const float Blend = 1.f - FMath::Exp(-Rate*Dt);
        float Next = Height + Goal*Dt + (Velocity-Goal)*Blend/Rate;
        Velocity += (Goal-Velocity)*Blend;
        if (!Direction && FMath::Abs(Velocity) < 25.f)
        {
            Next += Velocity/Rate;
            Velocity = 0;
        }
        if (FMath::Abs(Next) >= Limit) Velocity = 0;
        return FMath::Clamp(Next,-Limit,Limit);
    }

    constexpr float TwinLaserDuration = 4.f;
    constexpr float TwinLaserCycle = TwinLaserDuration + 2.f;
    constexpr float TwinLaserRange = 45900.f;
    void FireTwinLaser(UStaticMeshComponent& Hull, FVector Aim, float Damage, bool bPilot);

    // Object channels registered in DefaultEngine.ini. Filter before projectile movement stops.
    inline ECollisionChannel HullChannel(EShipFaction Faction)
    {
        constexpr ECollisionChannel Channels[Factions::Count] = {ECC_GameTraceChannel1, ECC_GameTraceChannel2, ECC_GameTraceChannel5, ECC_GameTraceChannel6, ECC_GameTraceChannel7};
        return Channels[int32(Faction)];
    }

    inline ECollisionChannel PlayerRoundChannel()
    {
        return ECC_GameTraceChannel3;
    }

    inline ECollisionChannel HostileRoundChannel()
    {
        return ECC_GameTraceChannel4;
    }

    // Solid asteroids are the only static objects that stop rounds.
    inline ECollisionChannel RockChannel()
    {
        return ECC_WorldStatic;
    }

    // Configure symmetric hull-vs-round collision responses matching RS2 C1/C2 exclusions.
    // Hull-vs-hull physical blocking is ignored so UCX bounding proxies never block flying
    // closely over or under a ship; true 3D hull contact is checked with HullsOverlap3D.
    inline void ConfigureHullCollision(UPrimitiveComponent* Hull, EShipFaction Faction)
    {
        if (!Hull) return;
        Hull->SetCollisionObjectType(HullChannel(Faction));
        Hull->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore); // Only rocks push the chase camera in.
        for (const EShipFaction Side : Factions::All) Hull->SetCollisionResponseToChannel(HullChannel(Side), ECR_Ignore);
        Hull->SetCollisionResponseToChannel(PlayerRoundChannel(), Factions::IsFoe(Faction) ? ECR_Block : ECR_Ignore);
        Hull->SetCollisionResponseToChannel(HostileRoundChannel(), ECR_Block); // A round ignores the hulls of its own side.
    }

    // Tight 3D oriented ellipsoid hull-contact check so pilots can fly cleanly
    // under or over ships without colliding against an oversized sphere.
    inline bool HullsOverlap3D(const FVector& LocA, float YawA, const FVector& HalfExtA,
                               const FVector& LocB, const FVector& HalfExtB)
    {
        const float Fit = 0.82f;
        const float RZ = FMath::Max(110.f, static_cast<float>(HalfExtA.Z + HalfExtB.Z) * Fit);
        const float DZ = static_cast<float>(LocB.Z - LocA.Z);
        if (FMath::Abs(DZ) > RZ) return false;

        const FVector Local = FRotator(0.f, YawA, 0.f).UnrotateVector(LocB - LocA);
        const float RX = FMath::Max(200.f, static_cast<float>(HalfExtA.X + HalfExtB.X) * Fit);
        const float RY = FMath::Max(180.f, static_cast<float>(HalfExtA.Y + HalfExtB.Y) * Fit);
        const float NormSq = FMath::Square(static_cast<float>(Local.X) / RX)
                           + FMath::Square(static_cast<float>(Local.Y) / RY)
                           + FMath::Square(DZ / RZ);
        return NormSq <= 1.0f;
    }

    // Full intercept used for player HUD lead reticle.
    inline FVector Intercept(const FVector& Origin, const FVector& Target, const FVector& Velocity, float Speed)
    {
        // Solve |Offset + Velocity * t| = Speed * t in three dimensions.
        const FVector Offset = Target - Origin;
        const double A = Speed * Speed - Velocity.SizeSquared();
        const double B = FVector::DotProduct(Offset, Velocity);
        const double C = Offset.SizeSquared();
        const double T = A > 0.0 ? (B + FMath::Sqrt(B * B + A * C)) / A : 0.0;
        return Target + Velocity * T;
    }

    // RS2 straight-shot lead (Grades 1 and 3): 80% of the earliest positive intercept time
    // when scaled result exceeds one 25 Hz reference tick (0.04s), otherwise direct aim.
    inline FVector InterceptStraightRS2(const FVector& Origin, const FVector& Target, const FVector& Velocity, float Speed)
    {
        const FVector Offset = Target - Origin;
        const double A = Velocity.SizeSquared() - static_cast<double>(Speed) * static_cast<double>(Speed);
        const double B = 2.0 * (FVector::DotProduct(Offset, Velocity));
        const double C = Offset.SizeSquared();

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
            return Target + Velocity * ScaledT;
        }
        return Target;
    }

    // Continuous swept test for two moving spheres crossing within one frame (prevents 30/60/120 FPS tunneling).
    inline bool SegmentsCross(const FVector& A0, const FVector& A1,
                                const FVector& B0, const FVector& B1,
                                float CombinedRadius, FVector& OutImpact)
    {
        const FVector RelP = A0 - B0;
        const FVector RelV = (A1 - A0) - (B1 - B0);
        const float VelSq = RelV.SizeSquared();
        const float T = VelSq > 1e-4f ? FMath::Clamp(-FVector::DotProduct(RelP, RelV) / VelSq, 0.f, 1.f) : 0.f;
        const FVector Closest = RelP + RelV * T;
        if (Closest.SizeSquared() <= CombinedRadius * CombinedRadius)
        {
            const FVector PA = FMath::Lerp(A0, A1, T);
            const FVector PB = FMath::Lerp(B0, B1, T);
            OutImpact = (PA + PB) * 0.5f;
            return true;
        }
        return false;
    }
}
