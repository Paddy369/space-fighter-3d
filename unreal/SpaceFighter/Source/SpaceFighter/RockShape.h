#pragma once

#include "CoreMinimal.h"

// A carved asteroid with one crater, shared by the scenery belt and the solid rocks.
struct FRockShape
{
    // Scenery has one crater. A solid rock is seen from close by and has many, from wide basins to small pits.
    explicit FRockShape(FRandomStream& Random, bool bInNear = false) : Seed(Random.VRand()*157.), bNear(bInNear)
    {
        Pits.Add({Random.VRand(), 2.45});
        for (int32 I = 0; bNear && I < 26; ++I) Pits.Add({Random.VRand(), 3. + 11.*FMath::Sqrt(I/25.)});
    }

    // The surface point of the unit rock in the direction of P.
    FVector Surface(const FVector& P) const;
    void Append(TArray<FVector>& Vertices, TArray<FVector>& Normals, TArray<int32>& Indices,
                int32 Steps, const FVector& Offset, const FVector& Scale) const;

private:
    struct FPit { FVector Where; double Tightness; };
    TArray<FPit, TInlineAllocator<1>> Pits;
    FVector Seed;
    bool bNear;
};
