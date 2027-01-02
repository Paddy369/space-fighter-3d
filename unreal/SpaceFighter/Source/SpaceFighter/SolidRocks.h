#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RockShape.h"
#include "SolidRocks.generated.h"

class AAIShip;
class UProceduralMeshComponent;

// An asteroid at flight height. It stops shots and beams of both sides and hurts whoever flies into it.
// The pilot can pass over or under every one. Medium rocks break up under fire.
UCLASS()
class ASolidRock : public AActor
{
    GENERATED_BODY()

public:
    ASolidRock();
    void Init(float Size, int32 Seed, bool bInBreakable);
    virtual float TakeDamage(float Amount, const FDamageEvent& Event, AController* By, AActor* Causer) override;
    virtual void Tick(float Dt) override;

    double GetReach() const { return Reach; }           // Widest horizontal radius.
    double GetHalfHeight() const { return HalfHeight; }
    bool IsBreakable() const { return bBreakable; }
    // How far a hull of this size sinks into the surface, and the way out.
    double Depth(const FVector& Where, const FRotator& Facing, const FVector& HalfExtents, FVector& Out) const;

protected:
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
    void Touch();
    void Break(bool bPilot);
    UProceduralMeshComponent* Carve(const FRockShape& From, const FVector& Size, int32 Steps, bool bSolid);

    struct FShard { TObjectPtr<UProceduralMeshComponent> Mesh; FVector Drift; FRotator Spin; };
    TArray<FShard> Shards;
    UPROPERTY()
    TObjectPtr<UProceduralMeshComponent> Body;
    TOptional<FRockShape> Shape;
    FVector Scale = FVector::OneVector;
    TMap<TWeakObjectPtr<AActor>, float> Bumped; // Last contact of each ship.
    double Reach = 0., HalfHeight = 0.;
    float SpinRate = 0.f, Health = 0.f, Crumbling = -1.f, NextChip = 0.f;
    bool bBreakable = false;
};

namespace SolidRocks
{
    // Rocks of a mission from the table in SolidRocks.cpp.
    void Spawn(UWorld& World, int32 Mission);
    void Clear(UWorld& World);
    // True if a rock lies on the line of fire.
    bool Blocks(const UWorld* World, const FVector& From, const FVector& To);
    // The nearest spot with this much room to every rock.
    FVector FindClear(const UWorld* World, FVector Where, double Room);
}
