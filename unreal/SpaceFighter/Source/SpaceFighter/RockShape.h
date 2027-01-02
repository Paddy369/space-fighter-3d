#pragma once

#include "CoreMinimal.h"

// A carved asteroid with one crater, shared by the scenery belt and the solid rocks.
struct FRockShape
{
    explicit FRockShape(FRandomStream& Random, float InGrit = 0.f) : Seed(Random.VRand()*157.), Pit(Random.VRand()), Grit(InGrit) {}

    // The surface point of the unit rock in the direction of P.
    FVector Surface(const FVector& P) const;
    void Append(TArray<FVector>& Vertices, TArray<FVector>& Normals, TArray<int32>& Indices,
                int32 Steps, const FVector& Offset, const FVector& Scale) const;

private:
    FVector Seed, Pit;
    float Grit; // Fine relief for rocks that are seen from close by.
};
