#pragma once

#include "CoreMinimal.h"
#include "ShipCatalog.h"
#include "Subsystems/WorldSubsystem.h"
#include "FleetCommand.generated.h"

class AAIShip;

// Small craft that gather, share one target and attack it from several sides.
struct FAttackWing
{
    TArray<TWeakObjectPtr<AAIShip>> Ships;
    TWeakObjectPtr<AActor> Target;
    bool bForming = true;
    float StateAge = 0.f;
    float TargetAge = 0.f;
};

/**
 * Plans for a whole fleet a few times a second. Ships keep flying and dodging on their
 * own (FleetTactics.cpp); this decides who fights together, against what, and when.
 */
UCLASS()
class SPACEFIGHTER_API UFleetCommandSubsystem : public UTickableWorldSubsystem
{
    GENERATED_BODY()

public:
    static constexpr int32 WingSize = 5;

    virtual void Tick(float DeltaTime) override;
    // True once enough Terran firepower is on the pilot. Others then favour the fleet.
    bool IsPilotCrowded() const { return PilotPressure >= PilotBudget; }
    bool IsPilotSwarmed() const { return PilotPressure > PilotBudget + 2; }
    int32 GetPilotPressure() const { return PilotPressure; }
    virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UFleetCommandSubsystem, STATGROUP_Tickables); }

private:
    void Plan(EShipFaction Faction, TArray<FAttackWing>& Wings, float Step);
    AActor* ChooseTarget(EShipFaction Faction, const FAttackWing& Wing, const TArray<FAttackWing>& Wings) const;
    static bool CanJoin(const AAIShip* Ship);
    static FVector Centre(const FAttackWing& Wing);

    TArray<FAttackWing> Katuri, Terran;
    float PlanTimer = 0.f;
    int32 PilotPressure = 0, PilotBudget = 10;
};
