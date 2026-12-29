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
        const TArray<float> Times = CurrentMission == 1 ? TArray<float>{5.65f, 8.f, 15.f, 21.f, 27.f, 30.f, 33.65f, 36.f, 42.f, 46.f, 51.f, 64.f, 68.f, 84.f}
            : CurrentMission == 2 ? TArray<float>{2.f, 3.8f, 5.f, 11.f, 28.f, 32.f, 45.f, 52.f} : TArray<float>{3.f, 6.25f, 7.f, 11.1f, 12.f, 21.f};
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
        UE_LOG(LogTemp, Display, TEXT("FlightCheck round mask %d"), int32(RoundMask));
        if (RoundMask != 15) return Fail(TEXT("missing weapon type"));
        const AAIShip* Ally = AlliedShips[0].Get();
        const AAIShip* Enemy = HostileShips[0].Get();
        if (!Ally || !Enemy || Ally->CurrentShield != Ally->MaxShield ||
            !FMath::IsNearlyEqual(Enemy->CurrentShield, Enemy->MaxShield - 20.f))
            return Fail(TEXT("overlapping shots failed to cross friendly hull"));
        bool bSteered = false, bBoosted = false, bStraight = false;
        for (TActorIterator<AFighterProjectile> It(GetWorld()); It; ++It)
        {
            const FVector P = It->GetActorLocation();
            if (It->GetRound() == EFlightRound::Seeker) bSteered = P.Y > 41500.f;
            if (It->GetRound() == EFlightRound::Rocket) bBoosted = P.X > 9400.f && FMath::Abs(P.Y - 30000.f) < 1.f;
            if (It->GetRound() == EFlightRound::Pulse) bStraight = P.X > 7000.f && P.X < 8900.f && FMath::Abs(P.Y - 20000.f) < 1.f;
        }
        if (!bSteered || !bBoosted || !bStraight) return Fail(TEXT("incorrect weapon trajectories"));
        for (int32 Mission = 2; Mission <= 4; ++Mission)
            UGameplayStatics::DeleteGameInSlot(FleetSlotPrefix + FString::FromInt(Mission), 0);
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
            if (InitialAllies != ExpectedVeterans + 5 || ReturningHulls.Num() != ExpectedVeterans)
                return Fail(TEXT("fleet not carried forward"));
            for (const auto& Entry : AlliedShips)
            {
                if (!Entry.IsValid() || Entry->bArriving || Entry->IsHidden() || !Entry->GetActorEnableCollision())
                    return Fail(TEXT("incomplete arrival"));
            }
            if (CurrentMission == 1)
            {
                for (const auto& Entry : HostileShips)
                    if (FVector::Dist2D(Player->GetActorLocation(), Entry->GetActorLocation()) < 44000.f)
                        return Fail(TEXT("ambush too close"));
            }
            UE_LOG(LogTemp, Display, TEXT("FlightCheck M%d fleet=%d veterans=%d"), CurrentMission, InitialAllies, ExpectedVeterans);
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
        ExpectedVeterans = CurrentMission == 2 ? EscapedAllies : GetAliveAlliesCount();
        const int32 AtStart = InitialAllies;
        RestartMission();
        SkipIntro();
        if (InitialAllies != AtStart) return Fail(TEXT("retry changed fleet size"));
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
            const TArray<FName> Expected = Checkpoints.FindChecked(CurrentMission + 1);
            Checkpoints.Reset();
            StartMission(CurrentMission + 1);
            if (ReturningHulls != Expected) return Fail(TEXT("checkpoint did not round-trip"));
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
        auto TestRound = [&](EFlightRound Round, float Lane, float Speed)
        {
            AFighterProjectile* Bolt = GetWorld()->SpawnActor<AFighterProjectile>(FVector(0, Lane, 0), FRotator::ZeroRotator);
            if (!Bolt) return;
            Bolt->InitProjectile(Player, FVector(Speed, 0, 0), FLinearColor::White, EShipFaction::Katuri, 1.f);
            Bolt->ConfigureRound(Round, Enemy);
        };
        TestRound(EFlightRound::Seeker, 40000.f, 8750.f);
        TestRound(EFlightRound::Rocket, 30000.f, 4600.f);
        TestRound(EFlightRound::Pulse, 20000.f, 7800.f);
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
        if (It->SourceFaction == EShipFaction::Terran)
        {
            bSawEnemyFire = true;
            RoundMask |= 1 << static_cast<uint8>(It->GetRound());
        }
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
