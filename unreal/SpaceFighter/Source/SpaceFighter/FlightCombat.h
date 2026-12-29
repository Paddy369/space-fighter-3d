#pragma once

#include "ShipCatalog.h"

namespace FlightCombat
{
    // Object channels registered in DefaultEngine.ini. Filter before projectile movement stops.
    inline ECollisionChannel HullChannel(EShipFaction Faction)
    {
        return Faction == EShipFaction::Katuri ? ECC_GameTraceChannel1 : ECC_GameTraceChannel2;
    }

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
}
