#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "FleetCheckpoint.generated.h"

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
