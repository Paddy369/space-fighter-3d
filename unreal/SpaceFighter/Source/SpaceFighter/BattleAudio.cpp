#include "BattleAudio.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

void UBattleAudio::Play(UWorld* World, FName Cue, const FVector& Position, float Gain, float Interval)
{
    if (!World || !World->AllowAudioPlayback()) return;
    UBattleAudio* Mix = World->GetSubsystem<UBattleAudio>();
    APlayerController* PC = World->GetFirstPlayerController();
    if (!Mix || !PC) return;

    // Project the camera onto the battle plane so zooming doesn't mute the mix.
    FVector Eye;
    FRotator Rotation;
    PC->GetPlayerViewPoint(Eye, Rotation);
    const FVector Ray = Rotation.Vector();
    const FVector Focus = Ray.Z < -0.5 ? Eye - Ray * (Eye.Z / Ray.Z) : Eye;
    const float Distance = FVector::Dist2D(Focus, Position);
    const float Volume = Gain * (1.f - FMath::SmoothStep(5500.f, 52000.f, Distance));
    if (Volume < 0.012f) return;

    // Limit each sound cue independently to prevent clipping during dense volleys.
    double& Next = Mix->NextPlay.FindOrAdd(Cue);
    if (World->GetTimeSeconds() < Next) return;
    Next = World->GetTimeSeconds() + Interval;
    TObjectPtr<USoundBase>& Sound = Mix->Sounds.FindOrAdd(Cue);
    if (!Sound)
    {
        const FString Path = FString::Printf(TEXT("/Game/Audio/SFX_%s.SFX_%s"), *Cue.ToString(), *Cue.ToString());
        Sound = LoadObject<USoundBase>(nullptr, *Path);
    }
    if (Sound) UGameplayStatics::PlaySound2D(World, Sound, Volume, FMath::FRandRange(0.93f, 1.07f));
}
