#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "BattleAudio.generated.h"

class UAudioComponent;
class USoundBase;
class USceneComponent;
class USoundAttenuation;

UCLASS()
class UBattleAudio : public UWorldSubsystem
{
    GENERATED_BODY()

public:
    // World cues pan with their source. Cockpit cues stay centered and have
    // separate cooldowns so a distant turret can never steal a pilot shot.
    static void Play(UWorld* World, FName Cue, const FVector& Position, float Gain, float Interval = 0.09f);
    static UAudioComponent* PlayTwinBeam(USceneComponent* Emitter, bool bPilot);
    static void UpdateTwinBeamAudio(UAudioComponent* Comp, const FVector& WorldPos, bool bPilot);
    static void PlayLocal(UWorld* World, FName Cue, float Gain, float Interval = 0.f);
    virtual void OnWorldBeginPlay(UWorld& World) override;

private:
    USoundBase* GetTake(FName Cue, bool bLocal);
    bool CanPlay(FName Cue, float Interval, bool bLocal);

    UPROPERTY()
    TMap<FName, TObjectPtr<USoundBase>> Sounds;
    UPROPERTY()
    TObjectPtr<USoundAttenuation> Directional;

    TMap<FName, int32> TakeCounts;
    TMap<FName, int32> NextTake[2];
    TMap<FName, double> NextPlay[2];
    FRandomStream Variation{3486};
};
