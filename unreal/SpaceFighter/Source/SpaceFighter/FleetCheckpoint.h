#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "FleetCheckpoint.generated.h"

USTRUCT()
struct FEndlessRun
{
    GENERATED_BODY()

    UPROPERTY()
    int32 Score = 0;
    UPROPERTY()
    int32 Wave = 0;
    UPROPERTY()
    FString Difficulty;
};

// The best runs of the endless mode, highest score first.
UCLASS()
class UEndlessRecord : public USaveGame
{
    GENERATED_BODY()

public:
    static constexpr int32 Kept = 5;

    UPROPERTY()
    TArray<FEndlessRun> Runs;
};

// Best grade of each campaign mission and the ship the pilot flies.
UCLASS()
class UCampaignRecord : public USaveGame
{
    GENERATED_BODY()

public:
    UPROPERTY()
    TMap<int32, FString> Grades;

    UPROPERTY()
    int32 Missions = 17; // Campaign length when this was written.

    UPROPERTY()
    FName Hull = TEXT("vesper");

    // The pilot's career, see Career.h.
    UPROPERTY()
    TMap<FName, int32> Destroyed; // By the pilot, per ship class.
    UPROPERTY()
    TArray<FName> Medals;
    UPROPERTY()
    int32 Battles = 0;
    UPROPERTY()
    int32 Victories = 0;
    UPROPERTY()
    int32 ShipsLost = 0;
    UPROPERTY()
    int32 BonusGoals = 0;
    UPROPERTY()
    int32 PartsBroken = 0;
    UPROPERTY()
    int32 AceWins = 0;
    UPROPERTY()
    int32 BestChain = 0;
    UPROPERTY()
    float FlightSeconds = 0.f;
    UPROPERTY()
    bool bSchool = false; // Flight school passed.
};

// A snapshot of the ships carried into a mission, before its new reinforcements.
UCLASS()
class UFleetCheckpoint : public USaveGame
{
    GENERATED_BODY()

public:
    UPROPERTY()
    TArray<FName> Hulls;

    UPROPERTY()
    TArray<FName> Refits; // See PilotRefits.h.
};
