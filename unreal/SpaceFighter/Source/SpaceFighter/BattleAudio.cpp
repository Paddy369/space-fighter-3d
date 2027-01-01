#include "BattleAudio.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Pawn.h"
#include "GameMenu.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"

// Leave space for the continuous drive, boost and ambience beds under combat.
static constexpr float CombatGain = 1.65f;

void UBattleAudio::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!World.AllowAudioPlayback()) return;

    Directional = NewObject<USoundAttenuation>(this);
    Directional->Attenuation.bAttenuate = false;
    Directional->Attenuation.bSpatialize = true;
    Directional->Attenuation.bEnableReverbSend = false;

    // Preload short samples once. Round-robin variants keep sustained fire
    // intelligible without using the gameplay random stream.
    auto Cache = [this](const TCHAR* Name, int32 Count = 1)
    {
        TakeCounts.Add(Name, Count);
        for (int32 Index = 0; Index < Count; ++Index)
        {
            const FString Key = FString(Name) + (Index == 0 ? TEXT("") : Index == 1 ? TEXT("_B") : TEXT("_C"));
            const FString Path = FString::Printf(TEXT("/Game/Audio/SFX_%s.SFX_%s"), *Key, *Key);
            if (USoundBase* Sound = LoadObject<USoundBase>(nullptr, *Path))
            {
                Sounds.Add(FName(*Key), Sound);
            }
            else
            {
                UE_LOG(LogTemp, Error, TEXT("Missing combat audio %s"), *Path);
            }
        }
    };
    Cache(TEXT("Cannon"), 3);
    for (const TCHAR* Name : {TEXT("Pulse"), TEXT("PlasmaFire"), TEXT("Ion"), TEXT("SalvoFire"),
                             TEXT("Seeker"), TEXT("Rocket"), TEXT("ShieldHit"), TEXT("HullHit"),
                             TEXT("Explosion"), TEXT("Detonation"), TEXT("Intercept")})
    {
        Cache(Name, 2);
    }
    for (const TCHAR* Name : {TEXT("Boost"), TEXT("Flyby"), TEXT("TargetLock"), TEXT("Incoming"),
                             TEXT("ShieldBreak"), TEXT("Recharge"), TEXT("WeaponSwitch"), TEXT("Pickup"),
                             TEXT("Rift"), TEXT("WarpIn"), TEXT("WaveAlert"), TEXT("Victory"), TEXT("TwinLaser")})
    {
        Cache(Name);
    }
}

USoundBase* UBattleAudio::GetTake(FName Cue, bool bLocal)
{
    const int32 Count = TakeCounts.FindRef(Cue);
    if (Count < 2) return Sounds.FindRef(Cue);
    int32& Next = NextTake[bLocal].FindOrAdd(Cue);
    const int32 Index = Next;
    Next = (Next + 1) % Count;
    if (Index != 0)
    {
        const FName Key(*(Cue.ToString() + (Index == 1 ? TEXT("_B") : TEXT("_C"))));
        if (USoundBase* Sound = Sounds.FindRef(Key)) return Sound;
    }
    return Sounds.FindRef(Cue);
}

bool UBattleAudio::CanPlay(FName Cue, float Interval, bool bLocal)
{
    if (Interval <= 0.f) return true;
    double& Next = NextPlay[bLocal].FindOrAdd(Cue);
    const double Now = GetWorld()->GetTimeSeconds();
    if (Now < Next) return false;
    Next = Now + Interval;
    return true;
}

void UBattleAudio::PlayLocal(UWorld* World, FName Cue, float Gain, float Interval)
{
    if (!World || !World->AllowAudioPlayback()) return;
    UBattleAudio* Mix = World->GetSubsystem<UBattleAudio>();
    if (!Mix || !Mix->CanPlay(Cue, Interval, true)) return;
    if (USoundBase* Sound = Mix->GetTake(Cue, true))
    {
        const float Master = USpaceMenuSubsystem::GetMasterVolumeForWorld(World);
        if (Master <= 0.001f) return;
        const float Pitch = Mix->TakeCounts.FindRef(Cue) > 1 ? Mix->Variation.FRandRange(.97f, 1.03f) : 1.f;
        UGameplayStatics::PlaySound2D(World, Sound, Gain * CombatGain * Master, Pitch);
    }
}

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
    const float Far = FMath::SmoothStep(3500.f, 47500.f, Distance);
    const float Volume = CombatGain * Gain * (1.f - Far) * USpaceMenuSubsystem::GetMasterVolumeForWorld(World);
    if (Volume < 0.012f || !Mix->CanPlay(Cue, Interval, false)) return;

    if (USoundBase* Sound = Mix->GetTake(Cue, false))
    {
        const float Pitch = Mix->Variation.FRandRange(.94f, 1.045f);
        UAudioComponent* Source = UGameplayStatics::SpawnSoundAtLocation(
            World, Sound, Position, FRotator::ZeroRotator, Volume, Pitch, 0.f, Mix->Directional);
        if (Source && Far > .04f)
        {
            Source->SetLowPassFilterEnabled(true);
            Source->SetLowPassFilterFrequency(14800.f * FMath::Exp(-2.4f * Far));
        }
    }
}

UAudioComponent* UBattleAudio::PlayTwinBeam(USceneComponent* Emitter, bool bPilot)
{
    if (!Emitter) return nullptr;
    UWorld* World = Emitter->GetWorld();
    if (!World || !World->AllowAudioPlayback()) return nullptr;
    UBattleAudio* Mix = World->GetSubsystem<UBattleAudio>();
    USoundBase* Cue = Mix ? Mix->GetTake(TEXT("TwinLaser"), bPilot) : nullptr;
    if (!Cue) return nullptr;
    const APawn* Listener = UGameplayStatics::GetPlayerPawn(World, 0);
    const float Distance = Listener ? FVector::Dist(Listener->GetActorLocation(), Emitter->GetComponentLocation()) : 0.f;
    const float Level = bPilot ? .65f : .52f * (1.f - FMath::SmoothStep(3500.f, 47500.f, Distance));
    const float Gain = FMath::Max(0.001f, Level * CombatGain * USpaceMenuSubsystem::GetMasterVolumeForWorld(World));
    // One fixed-pitch four-second discharge, attenuated continuously as the pilot moves.
    return UGameplayStatics::SpawnSoundAttached(Cue, Emitter, NAME_None, FVector::ZeroVector,
        EAttachLocation::KeepRelativeOffset, true, Gain, 1.f, 0.f, bPilot ? nullptr : Mix->Directional.Get());
}

void UBattleAudio::UpdateTwinBeamAudio(UAudioComponent* Comp, const FVector& WorldPos, bool bPilot)
{
    if (!Comp || !Comp->IsPlaying()) return;
    const UWorld* World = Comp->GetWorld();
    if (!World) return;
    const APawn* Listener = UGameplayStatics::GetPlayerPawn(World, 0);
    const float Distance = Listener ? FVector::Dist(Listener->GetActorLocation(), WorldPos) : 0.f;
    const float Level = bPilot ? .65f : .52f * (1.f - FMath::SmoothStep(3500.f, 47500.f, Distance));
    const float Gain = Level * CombatGain * USpaceMenuSubsystem::GetMasterVolumeForWorld(World);
    Comp->SetVolumeMultiplier(FMath::Max(0.001f, Gain));
}
