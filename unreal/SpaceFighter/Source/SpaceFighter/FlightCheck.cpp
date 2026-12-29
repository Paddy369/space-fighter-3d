#include "MissionOneDirector.h"

#if WITH_EDITOR
#include "AIShip.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "FighterProjectile.h"
#include "Kismet/GameplayStatics.h"
#include "UnrealClient.h"

// Run the real timelines and weapon sweeps. Only pilot input and the final
// defeat fixture are scripted. No repositioning or damage overrides during combat.
void AMissionOneDirector::CheckFlight(float Dt)
{
    AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    auto Fail = [this](const TCHAR* Reason)
    {
        UE_LOG(LogTemp, Error, TEXT("FlightCheck FAIL M%d t=%.1f allies=%d jumped=%d enemies=%d: %s"),
            CurrentMission, ReviewTimeSum, GetAliveAlliesCount(), EscapedAllies, GetAliveHostilesCount(), Reason);
        FPlatformMisc::RequestExitWithStatus(false, 1);
    };
    ReviewTimeSum += Dt;
    if (FParse::Param(FCommandLine::Get(), TEXT("FlightShots")) && ReviewStage == 0)
    {
        // Capture the real briefing and engagement, without moving the cast.
        const TArray<float> Times = CurrentMission == 1 ? TArray<float>{8.f, 15.f, 21.f, 27.f, 30.f, 36.f, 42.f}
            : CurrentMission == 2 ? TArray<float>{4.f, 11.f, 32.f} : TArray<float>{3.f, 7.f, 12.f, 21.f};
        for (const float Time : Times)
        {
            if (ReviewTimeSum >= Time && ReviewTimeSum - Dt < Time)
            {
                const FString Filename = FString::Printf(TEXT("M%d-%02d.png"), CurrentMission, int32(Time));
                FScreenshotRequest::RequestScreenshot(ReviewOutDir / Filename, false, false);
            }
        }
    }
    if (!Player || ReviewTimeSum > 155.f) return Fail(TEXT("missing player or stalled mission"));
    // Overlapping shots must cross a friendly hull and both hit the enemy.
    if (ReviewStage == 1)
    {
        if (ReviewTimeSum < 1.f) return;
        const AAIShip* Ally = AlliedShips[0].Get();
        const AAIShip* Enemy = HostileShips[0].Get();
        if (!Ally || !Enemy || Ally->CurrentShield != Ally->MaxShield ||
            !FMath::IsNearlyEqual(Enemy->CurrentShield, Enemy->MaxShield - 20.f))
            return Fail(TEXT("overlapping shots failed to cross friendly hull"));
        UE_LOG(LogTemp, Display, TEXT("FlightCheck PASS"));
        FPlatformMisc::RequestExit(false);
        return;
    }
    if (Phase == EMissionPhase::IntroCutscene)
    {
        if (!Player->IsInCutscene()) return Fail(TEXT("pilot has control during briefing"));
        for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
        {
            if (!It->bCutsceneShip && It->IsActorTickEnabled()) return Fail(TEXT("early combat"));
        }
        if (CurrentMission == 1) UpdateM1Intro(Dt);
        else if (CurrentMission == 2) UpdateM2Intro(Dt);
        else UpdateM3Intro(Dt);
        if (Phase == EMissionPhase::CombatWave1)
        {
            const int32 Enemies[] = {6, 7, 10};
            if (GetAliveHostilesCount() != Enemies[CurrentMission - 1] ||
                GetAliveAlliesCount() != InitialAllies || Player->IsInCutscene())
                return Fail(TEXT("incorrect handoff"));
            UE_LOG(LogTemp, Display, TEXT("FlightCheck M%d handed over at %.1fs"), CurrentMission, ReviewTimeSum);
        }
        return;
    }
    if (Phase == EMissionPhase::Defeat) return Fail(TEXT("pilot or objective lost"));
    if (Phase == EMissionPhase::Victory)
    {
        if (!bSawEnemyFire || GetAliveHostilesCount() || (CurrentMission == 2 && !EscapedAllies))
            return Fail(TEXT("missing fire or premature victory"));
        UE_LOG(LogTemp, Display, TEXT("FlightCheck M%d won at %.1fs, hull=%.0f allies=%d jumped=%d"),
            CurrentMission, ReviewTimeSum, Player->CurrentHull, GetAliveAlliesCount(), EscapedAllies);
        RestartMission();
        SkipIntro();
        for (const auto& Ally : AlliedShips)
        {
            if (Ally.IsValid()) Ally->ForceExplode();
        }
        UpdateCombat(Dt);
        if (Phase != EMissionPhase::Defeat) return Fail(TEXT("lost fleet did not fail"));
        if (CurrentMission < 3)
        {
            ReviewTimeSum = 0.f;
            bSawEnemyFire = false;
            StartMission(CurrentMission + 1);
            return;
        }
        ReviewStage = 1;
        ReviewTimeSum = 0.f;
        ClearAllShips();
        const FVector Origin(0.f, 50000.f, 0.f);
        AAIShip* Ally = SpawnFleetShip(TEXT("nautilus"), EShipFaction::Katuri, Origin + FVector(6500, 0, 0), FRotator::ZeroRotator, false);
        AAIShip* Enemy = SpawnFleetShip(TEXT("bastion"), EShipFaction::Terran, Origin + FVector(15000, 0, 0), FRotator::ZeroRotator, false);
        if (!Ally || !Enemy) return Fail(TEXT("could not spawn test targets"));
        Ally->SetActorTickEnabled(false);
        Enemy->SetActorTickEnabled(false);
        for (int32 I = 0; I < 2; ++I)
        {
            AFighterProjectile* Bolt = GetWorld()->SpawnActor<AFighterProjectile>(Origin, FRotator::ZeroRotator);
            if (!Bolt) return Fail(TEXT("could not spawn test bolt"));
            Bolt->InitProjectile(Player, FVector(24000, 0, 0), FLinearColor::White, EShipFaction::Katuri, 10.f);
        }
        return;
    }

    UpdateCombat(Dt);
    if (IsCutsceneActive()) return;
    for (TActorIterator<AFighterProjectile> It(GetWorld()); It; ++It)
    {
        if (It->SourceFaction == EShipFaction::Terran) bSawEnemyFire = true;
        if (FMath::Abs(It->GetActorLocation().Z) > 0.1) return Fail(TEXT("bolt left plane"));
    }
    Player->LockedTarget.Reset();
    Player->EnsureValidTarget();
    AAIShip* Target = Player->GetLockedTarget();
    if (!Target) return;
    const FVector Lead = Player->ComputeLeadPoint(Target);
    const FVector Delta = Lead - Player->GetActorLocation();
    Player->bHasMouseAim = true;
    Player->WorldAimPoint = Lead;
    Player->SetActorRotation(FMath::RInterpConstantTo(Player->GetActorRotation(), Delta.Rotation(), Dt, Player->YawRateDeg));
    if (Delta.Size2D() > 12500.f)
        Player->Velocity += Player->GetActorForwardVector() * (Player->ThrustAcceleration * Dt);
    if (Delta.Size2D() > 20500.f) return;
    if (Player->FireTimer <= 0.f)
    {
        Player->FirePrimary();
        Player->FireTimer = Player->FireCooldown;
    }
    if (Player->SalvoTimer <= 0.f)
    {
        Player->FireSalvo();
        Player->SalvoTimer = Player->SalvoCooldown;
    }
}
#endif
