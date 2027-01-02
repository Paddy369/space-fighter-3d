// Special attacks of the Terran flagships and fortresses. Each is announced and can be dodged.
#include "MissionOneDirector.h"
#include "MissionMenu.h"

#include "AIShip.h"
#include "BattleAudio.h"
#include "BattleVFX.h"
#include "FighterPawn.h"
#include "FighterProjectile.h"
#include "GameConfig.h"
#include "Kismet/GameplayStatics.h"
#include "SpaceEffectActor.h"

namespace
{
    constexpr float Warning = 1.6f, Pause = 6.5f, Reach = 42000.f;
    constexpr int32 Rays = 9;
    constexpr float FanStep = 6.5f;       // Degrees between two slugs.
    constexpr float WaveSpeed = 15000.f, WaveHalfHeight = 1100.f;
    const FLinearColor Ember(1.f, .30f, .04f);
}

void AMissionOneDirector::UpdateBossAttacks(float Dt)
{
    AAIShip* Boss = CurrentMission == 12 || CurrentMission == 15 || CurrentMission == SafePassage || CurrentMission == MissionMenu::Finale ? BossOutpost.Get() : nullptr;
    if (!Boss || Boss->bDestroyed || Boss->bArriving)
    {
        BossMove = EBossMove::None;
        return;
    }
    TickBossAttack(*Boss, Dt);
}

void AMissionOneDirector::TickBossAttack(AAIShip& Boss, float Dt)
{
    auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    auto* FX = GetWorld()->GetSubsystem<UBattleVFX>();
    if (!Pilot || Pilot->bDestroyed) return;
    const float Was = BossClock;
    BossClock += Dt;
    const FVector Here = Boss.GetActorLocation(), There = Pilot->GetActorLocation();

    if (BossMove == EBossMove::None)
    {
        const float Hull = Boss.CurrentHull/FMath::Max(1.f, Boss.MaxHull);
        // A sheltered boss waits until its shield generators are gone.
        if (BossClock < Pause || Hull > .67f || Boss.IncomingDamageMultiplier < .5f || FVector::Dist(Here, There) > Reach) return;
        BossWave = Hull < .34f && !BossWave;
        BossMove = BossWave ? EBossMove::Shockwave : EBossMove::Broadside;
        BossClock = 0.f;
        BossOrigin = Here;
        BossAim = (There + Pilot->GetVelocityVector()*.8f - Here).GetSafeNormal();
        bBossHit = false;
        UE_LOG(LogTemp, Display, TEXT("Boss attack: %s by %s"), BossWave ? TEXT("shockwave") : TEXT("broadside"), *Boss.DisplayName);
        UBattleAudio::PlayLocal(GetWorld(), TEXT("TwinLaserCharge"), .34f, 0.f, BossWave ? .55f : .8f);
        return;
    }

    if (BossClock < Warning)
    {
        const float Ready = BossClock/Warning;
        if (!FX) return;
        if (BossMove == EBossMove::Shockwave)
            FX->Ring(Here, FMath::Lerp(9000.f, Boss.GetShipLengthCm()*.55f, Ready*Ready), Ember, 60.f + 140.f*Ready);
        else
            for (int32 I = 0; I < Rays; ++I)
                FX->AimLine(Here, Here + BossAim.RotateAngleAxis((I - Rays/2)*FanStep, FVector::UpVector)*Reach*.7f*Ready, Ember);
        return;
    }

    if (BossMove == EBossMove::Broadside)
    {
        for (int32 Volley = 0; Volley < 2; ++Volley)
        {
            const float At = Warning + Volley*.45f;
            if (Was >= At || BossClock < At) continue;
            UBattleAudio::Play(GetWorld(), TEXT("CapitalTurret"), Here, .9f);
            // The second volley fills the gaps of the first.
            for (int32 I = 0; I < Rays - Volley; ++I)
            {
                const FVector Dir = BossAim.RotateAngleAxis((I - Rays/2 + Volley*.5f)*FanStep, FVector::UpVector);
                FActorSpawnParameters Params;
                Params.Owner = &Boss;
                Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
                if (auto* Slug = GetWorld()->SpawnActor<AFighterProjectile>(Here + Dir*900., Dir.Rotation(), Params))
                {
                    Slug->InitProjectile(&Boss, Dir*FSpaceGameConfig::Get().CapitalTurretSpeed, Ember, Boss.Faction, 22.f, 1.9f, EShotStyle::Ion);
                    Slug->ConfigureRound(EFlightRound::Plasma, nullptr);
                }
            }
        }
        if (BossClock < Warning + .5f) return;
    }
    else
    {
        if (Was < Warning)
        {
            BossOrigin = Here;
            ASpaceEffectActor::SpawnExplosion(GetWorld(), Here, 2.4f);
            UBattleAudio::Play(GetWorld(), TEXT("CapitalBlast"), Here, .8f);
        }
        const float Radius = (BossClock - Warning)*WaveSpeed, Before = FMath::Max(0.f, Was - Warning)*WaveSpeed;
        if (FX) FX->Ring(BossOrigin, Radius, Ember, 260.f);
        const float Out = FVector::Dist2D(BossOrigin, There);
        if (!bBossHit && Out >= Before && Out < Radius)
        {
            bBossHit = true;
            if (FMath::Abs(There.Z - BossOrigin.Z) < WaveHalfHeight)
                UGameplayStatics::ApplyDamage(Pilot, 55.f, nullptr, &Boss, UDamageType::StaticClass());
            else AddFloat(There, TEXT("EVADED"), FLinearColor(.055f, 1.f, .56f));
        }
        if (Radius < Reach) return;
    }
    BossMove = EBossMove::None;
    BossClock = 0.f;
}

FString AMissionOneDirector::GetBossWarning() const
{
    if (IsAresAiming()) return TEXT("ARES GUNS   /   LEAVE THE CIRCLE");
    if (BossMove == EBossMove::None || (BossMove == EBossMove::Broadside && BossClock > Warning)) return FString();
    return BossMove == EBossMove::Broadside ? TEXT("BROADSIDE   /   LEAVE THE LINES") :
        bBossHit ? FString() : FString(TEXT("SHOCKWAVE   /   CLIMB OR DIVE"));
}
