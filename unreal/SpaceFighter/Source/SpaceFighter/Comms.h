#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "CommsScript.h"
#include "Comms.generated.h"

class UAudioComponent;
class UTexture2D;

// Radio messages with a voice, a subtitle and a face cam. Story lines queue up. Chatter
// plays only when the channel is free.
UCLASS()
class UCommsSubsystem : public UTickableWorldSubsystem
{
    GENERATED_BODY()

public:
    static constexpr float OpenSeconds = .32f, CloseSeconds = .30f;
    static constexpr int32 Poses = 8, Rows = 5;

    static float LengthOf(const FString& Id); // Spoken seconds, three for an unknown line.
    static void Say(const UWorld* World, const FString& Id, float Delay = 0.f);
    static void Chatter(const UWorld* World, std::initializer_list<const TCHAR*> Ids, float Cooldown);
    void Clear();

    struct FView
    {
        const FCommsLine* Line = nullptr;
        const FCommsCast* Cast = nullptr;
        UTexture2D* Face = nullptr;
        bool bHostile = false; // Captain Voss changes sides in M17.
        const TCHAR* Mouth = nullptr;
        float Time = 0.f;     // Since the channel opened.
        float Length = 0.f;   // Of the voice.
        float Presence = 0.f; // 0 closed, 1 fully open.
    };
    bool GetView(FView& Out) const;
    static int32 MouthAt(const FView& View, float Time);

    virtual void OnWorldBeginPlay(UWorld& World) override;
    virtual void Tick(float Dt) override;
    virtual TStatId GetStatId() const override;

private:
    struct FQueued { int32 Line; float Delay; };
    TArray<FQueued> Queue;
    int32 Current = INDEX_NONE;
    float Time = 0.f, Gap = 0.f;
    bool bVoiced = false, bClosed = false, bMuted = false;
    double NextChatter = 0.;
    UPROPERTY()
    TObjectPtr<UAudioComponent> Voice;
    UPROPERTY()
    TArray<TObjectPtr<UTexture2D>> Faces;
};
