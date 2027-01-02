#include "Comms.h"

#include "BattleAudio.h"
#include "Components/AudioComponent.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameMenu.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

namespace
{
    struct FTiming { const TCHAR* Id; float Length; const TCHAR* Mouth; };
    const FTiming Timings[] = {
#include "CommsTiming.inl"
    };

    int32 FindLine(const FString& Id)
    {
        for (int32 I = 0; I < UE_ARRAY_COUNT(CommsLines); ++I)
            if (Id == CommsLines[I].Id) return I;
        return INDEX_NONE;
    }

    const FTiming& TimingOf(int32 Line)
    {
        static const FTiming Silent{TEXT(""), 3.f, TEXT("")};
        for (const FTiming& Entry : Timings)
            if (FCString::Strcmp(Entry.Id, CommsLines[Line].Id) == 0) return Entry;
        return Silent;
    }
}
static_assert(UE_ARRAY_COUNT(CommsCast) == int32(ESpeaker::Count));

void UCommsSubsystem::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    // Keep the review captures of other suites free of story messages.
    FString Suite;
    FParse::Value(FCommandLine::Get(), TEXT("SelfReviewSuite="), Suite);
    bMuted = FParse::Param(FCommandLine::Get(), TEXT("SelfReview")) && Suite != TEXT("comms") && Suite != TEXT("flight");
    for (const FCommsCast& Member : CommsCast)
    {
        const FString Name = FString::Printf(TEXT("T_Comms_%s"), Member.Key);
        Faces.Add(LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Textures/%s.%s"), *Name, *Name)));
    }
}

void UCommsSubsystem::Say(const UWorld* World, const FString& Id, float Delay)
{
    UCommsSubsystem* Radio = World ? World->GetSubsystem<UCommsSubsystem>() : nullptr;
    const int32 Line = FindLine(Id);
    if (Radio && !Radio->bMuted && Line != INDEX_NONE) Radio->Queue.Add({Line, Delay});
}

float UCommsSubsystem::LengthOf(const FString& Id)
{
    const int32 Line = FindLine(Id);
    return Line == INDEX_NONE ? 3.f : TimingOf(Line).Length;
}

void UCommsSubsystem::Chatter(const UWorld* World, std::initializer_list<const TCHAR*> Ids, float Cooldown)
{
    UCommsSubsystem* Radio = World ? World->GetSubsystem<UCommsSubsystem>() : nullptr;
    // A cooldown of zero marks an answer to the pilot, which never waits.
    if (!Radio || Radio->Current != INDEX_NONE || Radio->Queue.Num() || (Cooldown > 0.f && World->GetTimeSeconds() < Radio->NextChatter)) return;
    Radio->NextChatter = FMath::Max(Radio->NextChatter, World->GetTimeSeconds() + Cooldown);
    Say(World, *(Ids.begin() + FMath::RandHelper(int32(Ids.size()))));
}

void UCommsSubsystem::Clear()
{
    Queue.Reset();
    if (Voice) Voice->Stop();
    Voice = nullptr;
    Current = INDEX_NONE;
    Gap = 0.f;
}

void UCommsSubsystem::Tick(float Dt)
{
    UWorld* World = GetWorld();
    if (Current == INDEX_NONE)
    {
        Gap -= Dt;
        if (!Queue.Num() || Gap > 0.f || (Queue[0].Delay -= Dt) > 0.f) return;
        Current = Queue[0].Line;
        Queue.RemoveAt(0);
        Time = 0.f;
        bVoiced = bClosed = false;
        UBattleAudio::PlayLocal(World, TEXT("CommsOpen"), .26f);
        return;
    }
    Time += Dt;
    const USpaceMenuSubsystem* Menu = USpaceMenuSubsystem::Get(World);
    const float Level = Menu ? Menu->GetMasterVolume() * Menu->GetVoiceVolume() : 1.f;
    const float Length = TimingOf(Current).Length;
    if (!bVoiced && Time >= OpenSeconds)
    {
        bVoiced = true;
        const FString Name = FString::Printf(TEXT("VO_%s"), CommsLines[Current].Id);
        USoundBase* Sound = World->AllowAudioPlayback()
            ? LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/Audio/Voice/%s.%s"), *Name, *Name)) : nullptr;
        if (Sound && (Voice = UGameplayStatics::CreateSound2D(World, Sound, FMath::Max(.001f, Level * 1.25f))) != nullptr)
        {
            Voice->bIsUISound = false; // Pause together with the game.
            Voice->Play();
        }
        if (UBattleAudio* Mix = World->GetSubsystem<UBattleAudio>()) Mix->DuckForVoice(Length);
    }
    if (Voice) Voice->SetVolumeMultiplier(FMath::Max(.001f, Level * 1.25f));
    if (!bClosed && Time >= OpenSeconds + Length)
    {
        bClosed = true;
        UBattleAudio::PlayLocal(World, TEXT("CommsClose"), .22f);
    }
    // Give the eye a moment to finish the subtitle.
    if (Time < OpenSeconds + Length + .45f + CloseSeconds) return;
    Current = INDEX_NONE;
    Voice = nullptr;
    Gap = .35f;
}

bool UCommsSubsystem::GetView(FView& Out) const
{
    if (Current == INDEX_NONE) return false;
    const FTiming& Timing = TimingOf(Current);
    const int32 Speaker = int32(CommsLines[Current].Speaker);
    Out.Line = &CommsLines[Current];
    Out.Cast = &CommsCast[Speaker];
    const FString Id = CommsLines[Current].Id;
    Out.bHostile = Out.Cast->bHostile && !(CommsLines[Current].Speaker == ESpeaker::Voss && (Id.StartsWith(TEXT("M17")) || Id.StartsWith(TEXT("M18"))));
    Out.Face = Faces.IsValidIndex(Speaker) ? Faces[Speaker].Get() : nullptr;
    Out.Mouth = Timing.Mouth;
    Out.Time = Time;
    Out.Length = Timing.Length;
    const float End = OpenSeconds + Timing.Length + .45f;
    Out.Presence = FMath::Clamp(FMath::Min(Time/OpenSeconds, 1.f - (Time-End)/CloseSeconds), 0.f, 1.f);
    return true;
}

int32 UCommsSubsystem::MouthAt(const FView& View, float At)
{
    const int32 Index = FMath::FloorToInt((At - OpenSeconds) * 20.f);
    return Index >= 0 && Index < FCString::Strlen(View.Mouth) ? View.Mouth[Index] - TEXT('0') : 0;
}

TStatId UCommsSubsystem::GetStatId() const
{
    RETURN_QUICK_DECLARE_CYCLE_STAT(UCommsSubsystem, STATGROUP_Tickables);
}
