#include "BattleAudio.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Pawn.h"
#include "GameMenu.h"
#include "FighterPawn.h"
#include "CombatRegistry.h"
#include "AIShip.h"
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
                             TEXT("Explosion"), TEXT("CapitalTurret"), TEXT("StrafePuff"), TEXT("Detonation"), TEXT("Intercept")})
    {
        Cache(Name, 2);
    }
    for (const TCHAR* Name : {TEXT("Boost"), TEXT("Flyby"), TEXT("TargetLock"), TEXT("Incoming"),
                             TEXT("ShieldBreak"), TEXT("Recharge"), TEXT("WeaponSwitch"), TEXT("Pickup"),
                             TEXT("Rift"), TEXT("WarpIn"), TEXT("WaveAlert"), TEXT("Victory"), TEXT("TwinLaser"),
                             TEXT("TwinLaserCharge"), TEXT("TwinLaserCool"), TEXT("CarrierLaunch"),
                             TEXT("AltitudeShift"), TEXT("BoostEmpty"), TEXT("HitTickShield"),
                             TEXT("HitTickHull"), TEXT("KillConfirm"), TEXT("LowHullWarn")})
    {
        Cache(Name);
    }
    for (const TCHAR* Name : {TEXT("Music_Calm"), TEXT("Music_Skirmish"), TEXT("Music_Armada")})
    {
        Cache(Name);
        Music.Add(UGameplayStatics::SpawnSound2D(&World, Sounds.FindRef(Name), .0001f, 1.f, 0.f, nullptr, false, false));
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

void UBattleAudio::PlayLocal(UWorld* World, FName Cue, float Gain, float Interval, float PitchScale)
{
    if (!World || !World->AllowAudioPlayback()) return;
    UBattleAudio* Mix = World->GetSubsystem<UBattleAudio>();
    if (!Mix || !Mix->CanPlay(Cue, Interval, true)) return;
    if (USoundBase* Sound = Mix->GetTake(Cue, true))
    {
        const float Master = USpaceMenuSubsystem::GetMasterVolumeForWorld(World);
        if (Master <= 0.001f) return;
        const float Pitch = Mix->TakeCounts.FindRef(Cue) > 1 ? Mix->Variation.FRandRange(.97f, 1.03f) : 1.f;
        if (Cue == "SalvoFire" || Cue == "ShieldBreak" || Cue == "HullHit" || Cue == "WaveAlert" || Cue == "Victory")
            Mix->DuckTimer = .14f;
        UGameplayStatics::PlaySound2D(World, Sound, Gain * CombatGain * Master, Pitch * PitchScale);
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
    const int32 Tier = Cue == "TwinLaserCharge" || Cue == "Detonation" || Cue == "Rift" || Cue == "ShieldBreak" ? 1 :
        Cue == "Explosion" || Cue == "CapitalTurret" || Cue == "Rocket" || Cue == "CarrierLaunch" ||
        Cue == "Flyby" || Cue == "Intercept" ? 2 : 3;
    const float Level = CombatGain * Gain * (1.f - Far);
    const float Volume = Level * (Tier == 1 ? 1.f : Mix->WorldDuckGain) * USpaceMenuSubsystem::GetMasterVolumeForWorld(World);
    if (Volume < 0.012f || !Mix->CanPlay(Cue, Interval, false)) return;

    if (USoundBase* Sound = Mix->GetTake(Cue, false))
    {
        if (!Mix->ReserveVoice(Cue, Tier, Far)) return;
        const bool bRumble = Far >= .35f && (Cue == "Explosion" || Cue == "Detonation");
        const float Pitch = bRumble ? Mix->Variation.FRandRange(.84f, .92f) :
            Cue == "TwinLaserCharge" ? 1.f : Mix->Variation.FRandRange(.94f, 1.045f);
        UAudioComponent* Source = UGameplayStatics::SpawnSoundAtLocation(
            World, Sound, Position, FRotator::ZeroRotator, Volume, Pitch, 0.f, Mix->Directional);
        if (Source) Mix->Voices.Add(FActiveWorldVoice{Source, Cue, Level, Tier});
        if (Source && Far > .04f)
        {
            Source->SetLowPassFilterEnabled(true);
            Source->SetLowPassFilterFrequency(bRumble ? 8000.f * FMath::Exp(-2.8f * Far) : 14800.f * FMath::Exp(-2.4f * Far));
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
    if (!bPilot && !Mix->ReserveVoice(TEXT("TwinLaser"), 1, 0.f)) return nullptr;
    UAudioComponent* Source = UGameplayStatics::SpawnSoundAttached(Cue, Emitter, NAME_None, FVector::ZeroVector,
        EAttachLocation::KeepRelativeOffset, true, Gain, 1.f, 0.f, bPilot ? nullptr : Mix->Directional.Get());
    if (Source && !bPilot) Mix->Voices.Add(FActiveWorldVoice{Source, TEXT("TwinLaser"), Level, 1});
    return Source;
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

bool UBattleAudio::ReserveVoice(FName Cue, int32 Tier, float Far)
{
    Voices.RemoveAllSwap([](const FActiveWorldVoice& V){ return !V.Source.IsValid() || !V.Source->IsPlaying(); });
    int32 Same = 0, Mid = 0, Prominent = 0, Victim = INDEX_NONE;
    for (int32 I = 0; I < Voices.Num(); ++I)
    {
        const auto& V = Voices[I];
        Same += V.Cue == Cue;
        Mid += V.Tier == 2;
        Prominent += V.Tier <= 2;
        if (V.Tier > Tier && (Victim < 0 || V.Tier > Voices[Victim].Tier ||
            (V.Tier == Voices[Victim].Tier && V.Level < Voices[Victim].Level))) Victim = I;
    }
    if ((Tier == 1 && Same >= 4) || (Tier == 2 && Mid >= 10) ||
        (Tier == 3 && (Voices.Num() >= 18 || (Far > .72f && Prominent >= 8)))) return false;
    if (Voices.Num() < MaxWorldVoices) return true;
    if (Victim < 0) return false;
    Voices[Victim].Source->Stop();
    Voices.RemoveAtSwap(Victim);
    return true;
}

TStatId UBattleAudio::GetStatId() const
{
    RETURN_QUICK_DECLARE_CYCLE_STAT(UBattleAudio, STATGROUP_Tickables);
}

void UBattleAudio::Tick(float Dt)
{
    if (!Directional) return;
    const float Master = USpaceMenuSubsystem::GetMasterVolumeForWorld(GetWorld());
    const bool bDuck = DuckTimer > 0;
    DuckTimer -= Dt;
    WorldDuckGain = FMath::Lerp(WorldDuckGain, bDuck ? .58f : 1.f, 1.f - FMath::Exp(-Dt / (bDuck ? .035f : .30f)));
    for (auto& V : Voices)
        if (V.Source.IsValid() && V.Cue != "TwinLaser")
            V.Source->SetVolumeMultiplier(V.Level * Master * (V.Tier > 1 ? WorldDuckGain : 1.f));

    if ((ScanTimer -= Dt) <= 0.f)
    {
        ScanTimer = .25f;
        CombatIntensity = 0.f;
        const auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
        const auto* Registry = UCombatRegistrySubsystem::Get(GetWorld());
        if (Pilot && Registry && !Pilot->IsInCutscene() && !Pilot->bDestroyed)
        {
            int32 Count = 0;
            bool bDanger = Pilot->CurrentShield < Pilot->MaxShield*.2f || Pilot->CurrentHull < Pilot->MaxHull*.3f;
            for (const auto& Ref : Registry->GetAllShips())
            {
                if (!Ref.IsValid() || Ref->Faction == Pilot->GetFaction() || Ref->bDestroyed || Ref->bCutsceneShip) continue;
                ++Count;
                bDanger |= Ref->bIsCarrier || Ref->bIsBossOutpost || Ref->GetShipLengthCm() > 6000.f;
            }
            CombatIntensity = bDanger || Count >= 10 ? 1.f : Count ? .5f : 0.f;
        }
    }
    const auto* Menu = USpaceMenuSubsystem::Get(GetWorld());
    for (int32 I = 0; I < Music.Num(); ++I)
    {
        const float Target = FMath::Max(0.f, 1.f - FMath::Abs(CombatIntensity*2.f - I));
        StemGain[I] = FMath::FInterpTo(StemGain[I], Target, Dt, 1.2f);
        if (Music[I]) Music[I]->SetVolumeMultiplier(Master * (Menu ? Menu->GetMusicVolume() : .65f) * StemGain[I]);
    }
}
