#include "BattleAudio.h"
#include "Hazards.h"
#include "EngineUtils.h"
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
#include "Sound/SoundSubmix.h"

// Leave space for the continuous drive, boost and ambience beds under combat.
static constexpr float CombatGain = 1.65f;

static FName TakeKey(FName Cue, int32 Index)
{
    static const TCHAR* Suffixes[] = {TEXT(""), TEXT("_B"), TEXT("_C"), TEXT("_D"), TEXT("_E"), TEXT("_F")};
    return Index ? FName(*(Cue.ToString() + Suffixes[FMath::Min(Index, 5)])) : Cue;
}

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
            const FString Key = TakeKey(Name, Index).ToString();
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
    Cache(TEXT("Cannon"), 6);
    for (const TCHAR* Name : {TEXT("Pulse"), TEXT("ShieldHit"), TEXT("HullHit"), TEXT("Explosion"), TEXT("Pop"), TEXT("CapitalTurret")})
    {
        Cache(Name, 4);
    }
    for (const TCHAR* Name : {TEXT("PlasmaFire"), TEXT("Ion"), TEXT("SalvoFire"),
                             TEXT("Seeker"), TEXT("Rocket"), TEXT("StrafePuff"), TEXT("Detonation"), TEXT("Intercept"),
                             TEXT("CapitalBlast"), TEXT("Thunder")})
    {
        Cache(Name, 2);
    }
    for (const TCHAR* Name : {TEXT("Boost"), TEXT("Flyby"), TEXT("TargetLock"), TEXT("Incoming"),
                             TEXT("ShieldBreak"), TEXT("Recharge"), TEXT("WeaponSwitch"), TEXT("Pickup"),
                             TEXT("Rift"), TEXT("WarpIn"), TEXT("WaveAlert"), TEXT("Victory"), TEXT("TwinLaser"),
                             TEXT("TwinLaserCharge"), TEXT("TwinLaserCool"), TEXT("CarrierLaunch"),
                             TEXT("AltitudeShift"), TEXT("BoostEmpty"), TEXT("HitTickShield"),
                             TEXT("HitTickHull"), TEXT("KillConfirm"), TEXT("LowHullWarn"),
                             TEXT("UIMove"), TEXT("UIConfirm"), TEXT("UIBack"), TEXT("UIDeny"), TEXT("UITick"),
                             TEXT("MissionStart"), TEXT("Chain"), TEXT("CommsOpen"), TEXT("CommsClose"), TEXT("CannonTail"),
                             TEXT("SalvoCharge"), TEXT("StingCapital"), TEXT("StingWave"), TEXT("StingLast"),
                             TEXT("MineBeep"), TEXT("MineBlast"), TEXT("Defeat")})
    {
        Cache(Name);
    }
    for (const TCHAR* Name : {TEXT("Music_Calm"), TEXT("Music_Skirmish"), TEXT("Music_Armada"), TEXT("Music_Boss")})
    {
        Cache(Name);
        Music.Add(UGameplayStatics::SpawnSound2D(&World, Sounds.FindRef(Name), .0001f, 1.f, 0.f, nullptr, false, false));
    }
    for (const TCHAR* Name : {TEXT("DistantBattle"), TEXT("StormHum"), TEXT("Heartbeat")})
    {
        Cache(Name);
        Ambience.Add(UGameplayStatics::SpawnSound2D(&World, Sounds.FindRef(Name), .0001f, 1.f, 0.f, nullptr, false, false));
    }
}

USoundBase* UBattleAudio::GetTake(FName Cue, bool bLocal)
{
    const int32 Count = TakeCounts.FindRef(Cue);
    if (Count < 2) return Sounds.FindRef(Cue);
    // Any take except the last one.
    int32& Last = NextTake[bLocal].FindOrAdd(Cue);
    Last = (Last + Variation.RandRange(1, Count - 1)) % Count;
    USoundBase* Sound = Sounds.FindRef(TakeKey(Cue, Last));
    return Sound ? Sound : Sounds.FindRef(Cue).Get();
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
        const float Master = USpaceMenuSubsystem::GetEffectsVolumeForWorld(World);
        if (Master <= 0.001f) return;
        const float Pitch = Mix->TakeCounts.FindRef(Cue) > 1 ? Mix->Variation.FRandRange(.95f, 1.05f) : 1.f;
        if (Cue == "SalvoFire" || Cue == "ShieldBreak" || Cue == "HullHit" || Cue == "WaveAlert" || Cue == "Victory" || Cue == "Defeat")
            Mix->DuckTimer = .14f;
        UGameplayStatics::PlaySound2D(World, Sound, Gain * CombatGain * Master * Mix->Variation.FRandRange(.92f, 1.f), Pitch * PitchScale);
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
    const int32 Tier = Cue == "TwinLaserCharge" || Cue == "CapitalBlast" || Cue == "MineBlast" || Cue == "Detonation" || Cue == "Rift" || Cue == "ShieldBreak" ? 1 :
        Cue == "Explosion" || Cue == "CapitalTurret" || Cue == "Rocket" || Cue == "CarrierLaunch" ||
        Cue == "Flyby" || Cue == "Intercept" ? 2 : 3;
    const float Level = CombatGain * Gain * (1.f - Far);
    const float Volume = Level * (Tier == 1 ? 1.f : Mix->WorldDuckGain) * USpaceMenuSubsystem::GetEffectsVolumeForWorld(World);
    if (Volume < 0.012f || !Mix->CanPlay(Cue, Interval, false)) return;

    if (USoundBase* Sound = Mix->GetTake(Cue, false))
    {
        if (!Mix->ReserveVoice(Cue, Tier, Far)) return;
        const bool bBlast = Cue == "Explosion" || Cue == "Detonation" || Cue == "CapitalBlast";
        const bool bRumble = Far >= .35f && bBlast;
        const float Pitch = bRumble ? Mix->Variation.FRandRange(.84f, .92f) :
            Cue == "TwinLaserCharge" ? 1.f : Mix->Variation.FRandRange(.94f, 1.045f);
        UAudioComponent* Source = UGameplayStatics::SpawnSoundAtLocation(
            World, Sound, Position, FRotator::ZeroRotator, Volume, Pitch, 0.f, Mix->Directional);
        if (Source) Mix->Voices.Add(FActiveWorldVoice{Source, Cue, Level, Tier});
        // Far blasts arrive a moment after their flash.
        if (Source && bBlast && Far > .12f)
        {
            Source->Stop();
            Source->bAutoDestroy = false;
            Mix->Late.Add({Source, World->GetTimeSeconds() + Far * .55f});
        }
        if (Cue == "CapitalBlast") Mix->DuckTimer = .5f;
        const float Muffle = 1.f - .72f*Mix->Dread;
        if (Source && (Far > .04f || Muffle < .98f))
        {
            Source->SetLowPassFilterEnabled(true);
            Source->SetLowPassFilterFrequency(Muffle * (bRumble ? 8000.f * FMath::Exp(-2.8f * Far) : 14800.f * FMath::Exp(-2.4f * Far)));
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
    const float Gain = FMath::Max(0.001f, Level * CombatGain * USpaceMenuSubsystem::GetEffectsVolumeForWorld(World));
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
    const float Gain = Level * CombatGain * USpaceMenuSubsystem::GetEffectsVolumeForWorld(World);
    Comp->SetVolumeMultiplier(FMath::Max(0.001f, Gain));
}

bool UBattleAudio::ReserveVoice(FName Cue, int32 Tier, float Far)
{
    Voices.RemoveAllSwap([](const FActiveWorldVoice& V){ return !V.Source.IsValid() || (!V.Source->IsPlaying() && V.Source->bAutoDestroy); });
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
    const float Master = USpaceMenuSubsystem::GetEffectsVolumeForWorld(GetWorld());
    const bool bDuck = DuckTimer > 0;
    DuckTimer -= Dt;
    // Radio lines stay readable through a large battle.
    WorldDuckGain = FMath::Lerp(WorldDuckGain, bDuck ? .58f : VoiceDuck > 0 ? .70f : 1.f, 1.f - FMath::Exp(-Dt / (bDuck ? .035f : .30f)));
    const auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    const bool bAlive = Pilot && !Pilot->IsInCutscene() && !Pilot->bDestroyed;
    Dread = FMath::FInterpTo(Dread, bAlive ? FMath::Clamp((.32f - Pilot->CurrentHull/FMath::Max(1.f, Pilot->MaxHull))/.24f, 0.f, 1.f) : 0.f, Dt, 2.5f);
    for (auto& V : Voices)
        if (V.Source.IsValid() && V.Cue != "TwinLaser")
            V.Source->SetVolumeMultiplier(V.Level * Master * (V.Tier > 1 ? WorldDuckGain : 1.f));

    float Beds[3];
    MeasureAmbience(Beds[0], Beds[1]);
    Beds[2] = GetWorld()->IsPaused() ? 0.f : .62f*FMath::Sqrt(Dread);
    if (Ambience.IsValidIndex(2) && Ambience[2]) Ambience[2]->SetPitchMultiplier(1.f + .35f*Dread);
    for (int32 I = 0; I < Ambience.Num(); ++I)
    {
        BedGain[I] = FMath::FInterpTo(BedGain[I], Beds[I], Dt, 1.2f);
        if (Ambience[I]) Ambience[I]->SetVolumeMultiplier(FMath::Max(.0001f, BedGain[I] * Master * (I == 2 ? 1.f : WorldDuckGain)));
    }

    const double Now = GetWorld()->GetTimeSeconds();
    for (int32 I = Late.Num(); I-- > 0;)
    {
        if (Late[I].Due > Now) continue;
        if (UAudioComponent* Source = Late[I].Source.Get())
        {
            Source->bAutoDestroy = true;
            Source->Play();
        }
        Late.RemoveAtSwap(I);
    }

    // Music follows the danger around the pilot and changes only on a bar line.
    const double Bar = FMath::FloorToDouble(GetWorld()->GetRealTimeSeconds() / 2.);
    if (Bar != LastBar)
    {
        LastBar = Bar;
        // A pause calms the score as well.
        float Threat = MeasureThreat(BossPresence), Fall = .12f;
        if (GetWorld()->IsPaused()) Threat = BossPresence = 0.f, Fall = .35f;
        CombatIntensity = Threat > CombatIntensity ? Threat : FMath::Max(Threat, CombatIntensity - Fall);
    }
    const auto* Menu = USpaceMenuSubsystem::Get(GetWorld());
    const float Level = (Menu ? Menu->GetMasterVolume() * Menu->GetMusicVolume() : .65f);
    if (!NextSting.IsNone() && FMath::Fmod(GetWorld()->GetRealTimeSeconds(), .5) < Dt + .02)
    {
        if (USoundBase* Sound = Sounds.FindRef(NextSting)) UGameplayStatics::PlaySound2D(GetWorld(), Sound, Level * .85f);
        NextSting = NAME_None;
        StingDuck = 1.9f;
    }
    StingDuck -= Dt;
    MusicDuck = FMath::FInterpTo(MusicDuck, StingDuck > 0 ? .45f : VoiceDuck > 0 ? .50f : 1.f, Dt, 5.f);
    VoiceDuck -= Dt;
    for (int32 I = 0; I < Music.Num(); ++I)
    {
        // A boss takes over from the danger blend with equal power.
        const float Target = I == 3 ? FMath::Sqrt(BossPresence) :
            FMath::Sqrt(FMath::Max(0.f, 1.f - FMath::Abs(CombatIntensity*2.f - I)) * (1.f - BossPresence));
        StemGain[I] = FMath::FInterpTo(StemGain[I], Target, Dt, 1.6f);
        if (Music[I]) Music[I]->SetVolumeMultiplier(Level * StemGain[I] * MusicDuck);
    }
}

// The far battle grows with the ships that fight out of earshot. The storm fades in at its edge.
void UBattleAudio::MeasureAmbience(float& Battle, float& Storm) const
{
    Battle = Storm = 0.f;
    const auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    const auto* Registry = UCombatRegistrySubsystem::Get(GetWorld());
    if (!Pilot || !Registry || Pilot->IsInCutscene() || Pilot->bDestroyed) return;
    const FVector Here = Pilot->GetActorLocation();
    float Sides[2] = {};
    for (const auto& Ref : Registry->GetAllShips())
    {
        if (!Ref.IsValid() || Ref->bDestroyed || Ref->bCutsceneShip || Ref->bArriving) continue;
        Sides[Ref->Faction == Pilot->GetFaction()] += FMath::SmoothStep(12000.f, 32000.f, float(FVector::Dist2D(Ref->GetActorLocation(), Here)));
    }
    Battle = .30f * FMath::Min(1.f, FMath::Sqrt(FMath::Min(Sides[0], Sides[1]) / 14.f)); // Both sides must be there.
    for (TActorIterator<AIonStorm> It(GetWorld()); It; ++It)
        Storm = FMath::Max(Storm, .42f * (1.f - FMath::SmoothStep(It->GetRadius()*.7f, It->GetRadius()*1.5f, float(FVector::Dist2D(It->GetActorLocation(), Here)))));
}

float UBattleAudio::MeasureThreat(float& Boss) const
{
    Boss = 0.f;
    const auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    const auto* Registry = UCombatRegistrySubsystem::Get(GetWorld());
    if (!Pilot || !Registry || Pilot->IsInCutscene() || Pilot->bDestroyed) return 0.f;
    float Threat = 0.f;
    for (const auto& Ref : Registry->GetAllShips())
    {
        if (!Ref.IsValid() || Ref->Faction == Pilot->GetFaction() || Ref->bDestroyed || Ref->bCutsceneShip) continue;
        const float Near = 1.f - FMath::SmoothStep(22000.f, 65000.f, float(FVector::Dist2D(Ref->GetActorLocation(), Pilot->GetActorLocation())));
        if (Ref->bIsBossOutpost && !Ref->bArriving)
            Boss = FMath::Max(Boss, .85f * (1.f - FMath::SmoothStep(26000.f, 48000.f, float(FVector::Dist2D(Ref->GetActorLocation(), Pilot->GetActorLocation())))));
        const bool bLarge = Ref->bIsCarrier || Ref->bIsBossOutpost || Ref->GetShipLengthCm() > 6000.f;
        Threat += .02f + Near * (bLarge ? .30f : .09f);
    }
    if (Pilot->GetTimeSinceHit() < 5.f) Threat += .15f;
    if (Pilot->CurrentHull < Pilot->MaxHull * .3f) Threat += .35f;
    return FMath::Min(1.f, Threat);
}

void UBattleAudio::LinkBus(USoundSubmix* Bus, USoundSubmix* Parent)
{
    if (Bus && Parent) Bus->SetParentSubmix(Parent);
}

void UBattleAudio::Sting(UWorld* World, FName Cue)
{
    UBattleAudio* Mix = World && World->AllowAudioPlayback() ? World->GetSubsystem<UBattleAudio>() : nullptr;
    if (!Mix || World->GetTimeSeconds() < Mix->NextStingTime) return;
    Mix->NextSting = Cue;
    Mix->NextStingTime = World->GetTimeSeconds() + 7.;
}
