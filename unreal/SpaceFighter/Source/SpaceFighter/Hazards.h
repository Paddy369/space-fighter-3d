#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Hazards.generated.h"

class UProceduralMeshComponent;
class UStaticMeshComponent;

// A Terran mine. The pilot sets it off by coming close, a shot sets it off from afar.
// The blast hurts everyone, so a mine is also a weapon against the ships around it.
UCLASS()
class ASpaceMine : public AActor
{
    GENERATED_BODY()

public:
    ASpaceMine();
    virtual float TakeDamage(float Amount, const FDamageEvent& Event, AController* By, AActor* Causer) override;
    bool IsArmed() const { return Fuse > 0.f; }

    static constexpr float TriggerRange = 3300.f;
    static constexpr float BlastRange = 5200.f;

    virtual void Tick(float Dt) override;

private:
    void Explode();

    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> Body;
    TWeakObjectPtr<AController> Shooter;
    FRotator Spin = FRotator::ZeroRotator;
    float Fuse = 0.f;
    float Blink = 0.f;
};

// A drifting cloud that drains the shields of every ship inside it.
UCLASS()
class AIonStorm : public AActor
{
    GENERATED_BODY()

public:
    AIonStorm();
    void Init(float InRadius, const FVector& InDrift);
    float GetRadius() const { return Radius; }
    bool Contains(const FVector& Point) const;

    static constexpr float ShieldDrain = 45.f; // Per second.

    virtual void Tick(float Dt) override;

private:
    UPROPERTY()
    TArray<TObjectPtr<UStaticMeshComponent>> Clouds;
    FVector Drift = FVector::ZeroVector;
    float Radius = 15000.f;
    float NextBolt = 0.f;
};

namespace Hazards
{
    // Mines, storms and solid rocks of a mission, kept clear of the pilot's starting point.
    void Spawn(UWorld& World, int32 Mission, const FVector& Pilot);
    void Clear(UWorld& World);
    bool InStorm(const UWorld* World, const FVector& Point);
}
