#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "BattleAudio.generated.h"

class USoundBase;

UCLASS()
class UBattleAudio : public UWorldSubsystem
{
    GENERATED_BODY()

public:
    static void Play(UWorld* World, FName Cue, const FVector& Position, float Gain, float Interval = 0.09f);

private:
    UPROPERTY()
    TMap<FName, TObjectPtr<USoundBase>> Sounds;
    TMap<FName, double> NextPlay;
};
