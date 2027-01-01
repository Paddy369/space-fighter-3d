#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "BattleVFX.generated.h"

class AFighterProjectile;
class UStaticMeshComponent;
struct FBattleVisuals;

// One renderer per game world. Shots own the simulation, and a trail can
// dissipate for a few frames after its source actor has been destroyed.
UCLASS()
class UBattleVFX : public UWorldSubsystem
{
    GENERATED_BODY()

public:
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void OnWorldBeginPlay(UWorld& World) override;
    virtual void Deinitialize() override;

    void TraceRound(AFighterProjectile* Shot, FLinearColor Color, float Scale);
    void AttachEngines(UStaticMeshComponent* Hull, FLinearColor Color, float Scale);
    void Throttle(UStaticMeshComponent* Hull, float Power, bool bBoost, float Strafe = 0.f);
    void Muzzle(FVector Origin, FVector Heading, FLinearColor Color, float Scale);
    void BayFlare(FVector Origin, FLinearColor Color, float Alpha);
    void BeamCharge(FVector Origin, FVector Aim, float Alpha);
    void EmitRcsJet(FVector Origin, FVector Direction, float Scale);
    void WarpFlare(FVector Origin, FLinearColor Color);
    void BeamSparks(FVector Origin, FVector Normal);
    void Impact(FVector Origin, FLinearColor Color, float Scale, bool bExplosion = false);

private:
    void Render(UWorld* World, ELevelTick TickType, float Dt);
    TSharedPtr<FBattleVisuals> State;
    FDelegateHandle DrawHandle;
};
