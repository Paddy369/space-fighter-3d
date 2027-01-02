#include "MissionOneDirector.h"

#include "Comms.h"
#include "AIShip.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "CustomBattle.h"
#include "FleetCheckpoint.h"
#include "Hazards.h"
#include "SolidRocks.h"
#include "BattleVFX.h"
#include "MissionMenu.h"

#include "FighterPawn.h"
#include "FighterProjectile.h"
#include "GameFramework/HUD.h"
#include "GameMenu.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "SpaceEffectActor.h"
#include "SpaceEnvironment.h"
#include "SpacePowerup.h"
#include "UnrealClient.h"

// Deterministic 30 Hz storyboard for inspecting the real weapons and effects.
// Keep the camera and focus constant for the first five frames of comparison.
void AMissionOneDirector::UpdateEffectsReview(float Dt)
{
    static const TCHAR* Captures[] = {
        TEXT("01_cannon.png"), TEXT("02_beam.png"), TEXT("03_ion.png"), TEXT("04_rockets.png"),
        TEXT("05_salvo.png"), TEXT("06_seekers.png"), TEXT("07_shield.png"),
        TEXT("08_detonation.png"), TEXT("09_debris.png"), TEXT("10_arrival.png"), TEXT("11_pickups.png"),
        TEXT("12_afterburner.png"), TEXT("13_twinlaser.png")
    };
    if (ReviewStep >= UE_ARRAY_COUNT(Captures))
    {
        FinishSelfReview();
        return;
    }
    UWorld* World = GetWorld();
    APlayerController* PC = World->GetFirstPlayerController();
    AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(World, 0));
    if (!Player || !PC || !CutsceneCamera) return;
    ReviewTimeSum += Dt;
    ReviewFrameCount++;

    if (ReviewStage == 0)
    {
        ClearAllShips();
        if (AHUD* HUD = PC->GetHUD()) HUD->bShowHUD = false;
        Player->ResetFlightState(FTransform(FRotator(0,54,0), FVector(-1280,-2250,0)));
        Player->SetCutsceneControl(true);
        const bool bPilot = ReviewStep <= 5 || ReviewStep >= 11;
        if (ReviewStep == 12)
        {
            Player->ApplyShipByKey(TEXT("twinboom"));
            Player->ActiveWeaponMode = EPilotWeaponMode::Pulse;
            Player->bBoosting = false;
            Player->HullMesh->SetRelativeRotation(FRotator::ZeroRotator);
        }
        Player->HullMesh->SetVisibility(bPilot, true);
        Player->SetActorHiddenInGame(!bPilot);
        if (ReviewStep == 11)
        {
            Player->SetActorTickEnabled(false);
            Player->SetCutsceneControl(false);
            Player->bBoosting = true;
            Player->CurrentThrottle = 1.f;
        }
        PC->SetViewTarget(CutsceneCamera);
        PC->PlayerCameraManager->SetGameCameraCutThisFrame();
        const FVector Eye = ReviewStep == 11 ? FVector(-3300,-800,5650) :
                            ReviewStep <= 5 ? FVector(-4650,0,8100) : FVector(-5300,0,8770);
        CutsceneCamera->SetActorLocationAndRotation(Eye, (-Eye).Rotation());
        if (ReviewStep == 0)
        {
            for (TActorIterator<ASpaceEnvironment> It(World); It; ++It)
            {
                It->SetSectorVisuals(3);
                It->SetJumpPoint(false,FVector::ZeroVector);
            }
        }
        ReviewFramesLeft = 0;
        ReviewStage = 1;
    }

    if (ReviewStage == 1)
    {
        const int32 Frame = ReviewFramesLeft++;
        if (ReviewStep == 11)
        {
            const float Angle = .95f + (Frame-35)*.051f;
            const FVector Path(470 + 3800*(FMath::Sin(Angle)-FMath::Sin(.95f)),
                               1020 + 3800*(FMath::Cos(.95f)-FMath::Cos(Angle)), 0);
            Player->SetActorLocationAndRotation(Path,FRotator(0,FMath::RadiansToDegrees(Angle),0));
            Player->HullMesh->SetRelativeRotation(FRotator(0,0,-23));
            Player->Velocity = Player->GetActorForwardVector() * 5814.f;
            Player->UpdateExhaustVisuals(1.f,true);
            Player->UpdateDriveAudio(Dt);
        }
        else if (Frame == 11)
        {
            if (ReviewStep == 12) Player->FirePrimary();
            else if (ReviewStep < 4)
            {
                Player->ActiveWeaponMode = EPilotWeaponMode(ReviewStep);
                Player->BeamAmmo = Player->BoltAmmo = Player->RocketAmmo = 20;
                Player->FirePrimary();
            }
            else if (ReviewStep == 4) Player->FireSalvo();
            else if (ReviewStep == 5)
            {
                for (int32 I=0; I<3; ++I)
                {
                    const FVector Start(3300+I*450, -1250+I*2050, 0);
                    const FVector Velocity(-6100, -1800+I*1700, 0);
                    if (auto* Missile = World->SpawnActor<AFighterProjectile>(Start,Velocity.Rotation()))
                    {
                        const FLinearColor Hue = I == 0 ? FLinearColor(.025f,1.f,.16f) :
                            I == 1 ? FLinearColor(1.f,.008f,.24f) : FLinearColor(1.f,.11f,.02f);
                        Missile->InitProjectile(nullptr, Velocity, Hue, EShipFaction::Terran, 1.f);
                        Missile->ConfigureRound(I == 2 ? EFlightRound::Pulse : EFlightRound::Seeker, this);
                    }
                }
            }
            else if (ReviewStep == 6)
            {
                AAIShip* Craft = SpawnFleetShip(TEXT("vesper"), EShipFaction::Katuri, FVector::ZeroVector, FRotator(0,43,0), true);
                if (auto* FX = World->GetSubsystem<UBattleVFX>(); FX && Craft)
                    FX->ShieldSkin(Craft->HullMesh, FVector(480,760,0), FLinearColor(.03f,.63f,1.f), false);
                ASpaceEffectActor::SpawnHitSpark(World, FVector(480,760,0), FLinearColor(.07f,.76f,1.f), 1.25f);
            }
            else if (ReviewStep == 7 || ReviewStep == 8)
            {
                ASpaceEffectActor::SpawnExplosion(World, FVector::ZeroVector, 2.3f);
            }
            else if (ReviewStep == 9)
            {
                AAIShip* Craft = SpawnFleetShip(TEXT("vesper"), EShipFaction::Katuri,
                    FVector(650,1200,0), FRotator(0,52,0), true);
                if (Craft) ASpaceEffectActor::WarpIn(Craft,0);
            }
            else
            {
                for (int32 I=0; I<5; ++I)
                {
                    ASpacePowerup::SpawnPowerup(World, FVector(0,(I-2)*1830,0), EPowerupType(I), FVector::ZeroVector);
                }
            }
        }
        static const int32 Delays[] = {5,4,4,5,5,14,3,6,19,18,8,24,5};
        static_assert(UE_ARRAY_COUNT(Delays) == UE_ARRAY_COUNT(Captures));
        if (Frame == 11 + Delays[ReviewStep])
        {
            const FString Name = Captures[ReviewStep];
            RecordReviewShotTelemetry(Name, TEXT("Effects"));
            FScreenshotRequest::RequestScreenshot(ReviewOutDir / Name, false, false);
            ReviewStage = 2;
            ReviewFramesLeft = 6;
        }
    }
    else if (--ReviewFramesLeft <= 0)
    {
        ++ReviewStep;
        ReviewStage = 0;
    }
}

// Every kind of shot and impact as the pilot sees it: tactical distance, wide
// zoom and a bright sky. Close-ups in the effects suite hide soft edges.
void AMissionOneDirector::UpdateProjectileReview(float Dt)
{
    struct FShotView { const TCHAR* Name; int32 Sector; float Distance; int32 Scene; int32 Delay; };
    static const FShotView Views[] = {
        {TEXT("01_tactical_dark.png"), 3, 40500, 0, 8}, {TEXT("02_tactical_bright.png"), 11, 40500, 0, 8},
        {TEXT("03_wide_bright.png"), 17, 81000, 0, 10}, {TEXT("04_impacts.png"), 3, 24000, 1, 3},
        {TEXT("05_impacts_late.png"), 3, 24000, 1, 9}, {TEXT("06_blasts_start.png"), 3, 40500, 2, 3},
        {TEXT("07_blasts_peak.png"), 3, 40500, 2, 9}, {TEXT("08_blasts_late.png"), 3, 40500, 2, 20},
        {TEXT("09_wreck_start.png"), 3, 40500, 3, 24}, {TEXT("10_wreck_break.png"), 3, 40500, 3, 58},
        {TEXT("11_wreck_late.png"), 3, 40500, 3, 84}, {TEXT("12_muzzles.png"), 3, 15000, 4, 2},
        {TEXT("13_fighter_wrecks.png"), 3, 24000, 5, 11}, {TEXT("14_fighter_wrecks_late.png"), 3, 24000, 5, 30}
    };
    if (ReviewStep >= UE_ARRAY_COUNT(Views))
    {
        FinishSelfReview();
        return;
    }
    UWorld* World = GetWorld();
    APlayerController* PC = World->GetFirstPlayerController();
    AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(World, 0));
    if (!Player || !PC || !CutsceneCamera) return;
    const FShotView& View = Views[ReviewStep];
    ReviewTimeSum += Dt;
    ReviewFrameCount++;
    if (ReviewStage == 0)
    {
        ClearAllShips();
        for (TActorIterator<AFighterProjectile> It(World); It; ++It) It->Destroy();
        if (AHUD* HUD = PC->GetHUD()) HUD->bShowHUD = false;
        Player->SetCutsceneControl(true);
        Player->SetActorHiddenInGame(true);
        Player->SetActorLocation(FVector(0,-90000,0));
        for (TActorIterator<ASpaceEnvironment> It(World); It; ++It)
        {
            It->SetSectorVisuals(View.Sector);
            It->SetJumpPoint(false,FVector::ZeroVector);
        }
        PC->SetViewTarget(CutsceneCamera);
        PC->PlayerCameraManager->SetGameCameraCutThisFrame();
        const FRotator Angle(-66,0,0);
        CutsceneCamera->GetCameraComponent()->SetFieldOfView(62);
        CutsceneCamera->SetActorLocationAndRotation(-Angle.Vector()*View.Distance,Angle);
        ReviewFramesLeft = 0;
        ReviewStage = 1;
        return;
    }
    if (ReviewStage == 2)
    {
        if (--ReviewFramesLeft <= 0) { ++ReviewStep; ReviewStage = 0; }
        return;
    }
    constexpr int32 Start = 14;
    const int32 Frame = ReviewFramesLeft++;
    if (Frame == 2 && (View.Scene == 1 || View.Scene == 3 || View.Scene == 5))
    {
        static const TCHAR* Keys[] = {TEXT("dart"),TEXT("bulwark"),TEXT("halberd")};
        for (int32 I=0; I<(View.Scene == 3 ? 1 : 6); ++I)
        {
            AAIShip* Ship = SpawnFleetShip(View.Scene == 3 ? TEXT("haven") : View.Scene == 1 ? Keys[I%3] : I < 3 ? Keys[I%2] : TEXT("talon"),
                View.Scene == 5 && I > 2 ? EShipFaction::Katuri : EShipFaction::Terran,
                View.Scene != 3 ? FVector(I < 3 ? 3000 : -3600,(I%3-1)*8200,0) : FVector::ZeroVector, FRotator(0,-65,0), true);
            if (Ship) Ship->SetActorTickEnabled(View.Scene != 1);
        }
    }
    if (Frame == Start)
    {
        if (View.Scene == 0)
        {
            struct FLane { EShotStyle Style; EFlightRound Round; FLinearColor Color; float Scale, Speed; EShipFaction Side; };
            const FLane Lanes[] = {
                {EShotStyle::Cannon,EFlightRound::Plasma,{.005f,.67f,1},1.08f,30000,EShipFaction::Katuri},
                {EShotStyle::Beam,EFlightRound::Plasma,{.24f,.065f,1},1.28f,39600,EShipFaction::Katuri},
                {EShotStyle::Ion,EFlightRound::Plasma,{1,.55f,.008f},1.48f,39600,EShipFaction::Katuri},
                {EShotStyle::Salvo,EFlightRound::Plasma,{1,.015f,.57f},1.95f,34500,EShipFaction::Katuri},
                {EShotStyle::Rocket,EFlightRound::Rocket,{1,.14f,.02f},1.32f,12000,EShipFaction::Terran},
                {EShotStyle::Seeker,EFlightRound::Seeker,{.05f,1,.2f},1,10000,EShipFaction::Terran},
                {EShotStyle::Pulse,EFlightRound::Pulse,{1,.3f,.05f},1,14000,EShipFaction::Terran},
                {EShotStyle::Cannon,EFlightRound::Plasma,{1,.08f,.02f},1.6f,15000,EShipFaction::Terran},
            };
            const float Zoom = View.Distance/40500.f;
            for (int32 I=0; I<UE_ARRAY_COUNT(Lanes); ++I)
                for (float Side : {-1.f,1.f})
                {
                    const FLane& Lane = Lanes[I];
                    const FVector Dir = FRotator(0,82,0).Vector();
                    const FVector Target((3.5f-I)*2450*Zoom+Side*190, (Side*9000-2500)*Zoom, 0);
                    const FVector Loc = Target - Dir*Lane.Speed*View.Delay/30.f;
                    if (auto* Shot = World->SpawnActor<AFighterProjectile>(Loc,Dir.Rotation()))
                    {
                        Shot->InitProjectile(nullptr,Dir*Lane.Speed,Lane.Color,Lane.Side,1.f,Lane.Scale,Lane.Style);
                        if (Lane.Round != EFlightRound::Plasma) Shot->ConfigureRound(Lane.Round,nullptr);
                    }
                }
        }
        else if (View.Scene == 1)
        {
            int32 I = 0;
            TArray<AAIShip*> Ships;
            for (TActorIterator<AAIShip> It(World); It; ++It) if (!It->bDestroyed) Ships.Add(*It);
            for (AAIShip* Ship : Ships)
            {
                // Top row keeps its shields, the bottom row takes hull hits.
                if (I >= 3) Ship->CurrentShield = 0;
                const EShotStyle Style = I%3 == 0 ? EShotStyle::Cannon : I%3 == 1 ? EShotStyle::Ion : EShotStyle::Salvo;
                const FVector Dir = FRotator(0,20,0).Vector();
                const FVector Loc = Ship->GetActorLocation() - Dir*(Ship->GetShipLengthCm()*.5f+2200);
                if (auto* Shot = World->SpawnActor<AFighterProjectile>(Loc,Dir.Rotation()))
                    Shot->InitProjectile(nullptr,Dir*30000,Style == EShotStyle::Ion ? FLinearColor(1,.55f,.008f) :
                        Style == EShotStyle::Salvo ? FLinearColor(1,.015f,.57f) : FLinearColor(.005f,.67f,1),
                        EShipFaction::Katuri,20.f,1.2f,Style);
                ++I;
            }
        }
        else if (View.Scene == 4)
        {
            struct FGun { EShotStyle Key; FLinearColor Value; };
            const FGun Guns[] = {
                {EShotStyle::Cannon,{.005f,.67f,1}}, {EShotStyle::Beam,{.24f,.065f,1}}, {EShotStyle::Ion,{1,.55f,.008f}}, {EShotStyle::Salvo,{1,.015f,.57f}},
                {EShotStyle::Rocket,{1,.14f,.02f}}, {EShotStyle::Seeker,{.05f,1,.2f}}, {EShotStyle::Pulse,{1,.3f,.05f}}};
            if (auto* FX = World->GetSubsystem<UBattleVFX>())
                for (int32 I=0; I<UE_ARRAY_COUNT(Guns); ++I)
                    FX->Muzzle(FVector(I < 4 ? 1800 : -2000,(I%4-1.5f)*3600,0),FRotator(0,20,0).Vector(),Guns[I].Value,1.5f,Guns[I].Key,FVector::ZeroVector);
        }
        else if (View.Scene == 2)
        {
            const float Scales[] = {.6f,.92f,1.6f,2.8f,4.6f};
            for (int32 I=0; I<5; ++I)
                ASpaceEffectActor::SpawnExplosion(World,FVector((I%2 ? -4200 : 4200),(I-2)*9000,0),Scales[I]);
        }
        else
        {
            TArray<AAIShip*> Doomed;
            for (TActorIterator<AAIShip> It(World); It; ++It) if (!It->bDestroyed) Doomed.Add(*It);
            for (AAIShip* Ship : Doomed) Ship->ForceExplode(false);
        }
    }
    if (Frame == Start + View.Delay)
    {
        RecordReviewShotTelemetry(View.Name,TEXT("Projectiles"));
        FScreenshotRequest::RequestScreenshot(ReviewOutDir / View.Name,false,false);
        ReviewStage = 2;
        ReviewFramesLeft = 6;
    }
}

// A carrier and a battleship, whole and then with parts shot away.
void AMissionOneDirector::UpdatePartsReview(float Dt)
{
    static const TCHAR* Names[] = {TEXT("01_whole.png"), TEXT("02_breaking.png"), TEXT("03_wounded.png"), TEXT("04_chase.png"), TEXT("05_rook.png"),
        TEXT("06_mines.png"), TEXT("07_mine_blast.png"), TEXT("08_storm.png"), TEXT("09_storm_chase.png"),
        TEXT("10_broadside.png"), TEXT("11_slugs.png"), TEXT("12_shockwave.png"),
        TEXT("13_ares_circle.png"), TEXT("14_ares_shot.png"), TEXT("15_rocks.png"), TEXT("16_rocks_chase.png"), TEXT("17_rock_break.png"), TEXT("18_elites.png")};
    static const int32 Frames[] = {30, 46, 110, 150, 262, 290, 303, 360, 400, 440, 464, 510, 564, 603, 680, 730, 748, 830};
    AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(),0));
    if (ReviewStep >= UE_ARRAY_COUNT(Names) || !Player) return FinishSelfReview();
    ReviewTimeSum += Dt;
    ReviewFrameCount++;
    const int32 Frame = ReviewFramesLeft++;
    if (Frame == 0)
    {
        StartMission(8);
        SkipIntro();
        ClearAllShips();
        Player->ResetFlightState(FTransform(FVector(-15500, 0, 0)));
        for (int32 I = 0; I < 2; ++I)
            if (AAIShip* Ship = SpawnFleetShip(I ? TEXT("haven") : TEXT("bastion"), EShipFaction::Terran,
                FVector(-9500, I ? 9500 : -4500, 0), FRotator(0, I ? 120 : 60, 0), false))
            {
                Ship->Spec.WeaponRange = Ship->Spec.MaxSpeed = 1.f;
                Ship->CarrierLaunchRemaining = 0;
                if (!I) Player->LockedTarget = Ship;
            }
    }
    if (Frame == 36)
        for (const auto& Ref : HostileShips)
            if (AAIShip* Ship = Ref.Get())
            {
                Ship->CurrentShield = 0.f;
                Ship->TimeSinceHit = -60.f;
                for (int32 I = 0; I < Ship->Parts.Num(); I += 2)
                {
                    Ship->BreakPart(Ship->Parts[I], true);
                    if (Ship->Parts.IsValidIndex(I+1)) Ship->Parts[I+1].Health = .6f;
                }
            }
    if (Frame == 112) Player->ToggleCameraStyle();
    if (Frame == 152)
    {
        ClearAllShips();
        Player->ToggleCameraStyle();
        if (AAIShip* Rook = SpawnAce(Player->GetActorLocation() + FVector(9000, 15000, 0), 800.f, 500.f, true)) Rook->SetActorTickEnabled(true);
    }
    if (Frame == 264)
    {
        ClearAllShips();
        Player->ResetFlightState(FTransform(FVector(-15500, 0, 0)));
        for (const FVector& Where : {FVector(-9000, -4200, 300), FVector(-5600, 1500, -500), FVector(-9500, 5600, 0)})
            GetWorld()->SpawnActor<ASpaceMine>(Where, FRotator(20, 40, 0));
        SpawnFleetShip(TEXT("corsair"), EShipFaction::Terran, FVector(-2600, 1200, 0), FRotator(0, 200, 0), false);
    }
    if (Frame == 292)
        for (TActorIterator<ASpaceMine> It(GetWorld()); It; ++It)
            if (It->GetActorLocation().X > -6000.) UGameplayStatics::ApplyDamage(*It, 5.f, nullptr, this, nullptr);
    if (Frame == 306)
    {
        ClearAllShips();
        if (auto* Storm = GetWorld()->SpawnActor<AIonStorm>(FVector(-9000, 3000, 0), FRotator::ZeroRotator)) Storm->Init(15000.f, FVector::ZeroVector);
        SpawnFleetShip(TEXT("halberd"), EShipFaction::Terran, FVector(-5000, 3500, 0), FRotator(0, 200, 0), false);
    }
    if (Frame == 359 || Frame == 399) // A bolt on the captured frame.
        if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>()) FX->Lightning(FVector(-13500, 3500, -400), FVector(-6500, -500, 0), FLinearColor(.30f, .55f, 1.f));
    if (Frame == 362 || Frame == 402) Player->ToggleCameraStyle();
    if (Frame == 402)
    {
        ClearAllShips();
        BossOutpost = SpawnFleetShip(TEXT("bastion"), EShipFaction::Terran, FVector(-4500, 2500, 0), FRotator(0, 200, 0), false, false, TEXT("TFS Sovereign"));
    }
    if (Frame == 616) // The real field of a mission, with a duel across it.
    {
        ClearAllShips();
        BossMove = EBossMove::None;
        SolidRocks::Spawn(*GetWorld(), 8);
        Player->ResetFlightState(FTransform(FVector(-12000, 3000, 0)));
        for (const bool bFriend : {true, false})
            if (AAIShip* Ship = SpawnFleetShip(bFriend ? TEXT("sickle") : TEXT("halberd"), bFriend ? EShipFaction::Katuri : EShipFaction::Terran,
                FVector(bFriend ? -14000 : 9500, bFriend ? 9500 : 10500, 0), FRotator(0, bFriend ? 0 : 180, 0), false)) Ship->SetActorTickEnabled(true);
    }
    if (Frame == 684) Player->ToggleCameraStyle();
    if (Frame > 616 && Frame % 5 == 0) Player->FirePrimary();
    if (Frame == 760)
    {
        ClearAllShips();
        Player->ToggleCameraStyle();
        Player->ResetFlightState(FTransform(FVector(-12000, 0, 0)));
        const TCHAR* Keys[] = {TEXT("bulwark"), TEXT("corsair"), TEXT("anvil"), TEXT("anvil"), TEXT("dart")};
        const FVector Places[] = {{1500, 0, 0}, {-4500, -6500, 0}, {-1500, 5000, 0}, {3500, -5500, 0}, {4500, 5500, 0}};
        for (int32 I = 0; I < 5; ++I)
        {
            AAIShip* Ship = SpawnFleetShip(Keys[I], EShipFaction::Terran, Places[I], FRotator(0, 180, 0), false);
            Ship->bEliteAsked = true;
            if (I < 2) Ship->MakeElite(I ? EElite::Duelist : EElite::Warden);
        }
    }
    if (Frame > 760) UpdateElites(Dt);
    if (Frame == 734)
        for (TActorIterator<ASolidRock> It(GetWorld()); It; ++It)
            if (It->IsBreakable()) UGameplayStatics::ApplyDamage(*It, 1000.f, nullptr, this, nullptr);
    if (Frame > 402 && BossOutpost.IsValid())
    {
        BossOutpost->CurrentHull = BossOutpost->MaxHull * (Frame < 470 ? .6f : .2f);
        if (Frame == 403 || Frame == 470)
        {
            BossMove = EBossMove::None;
            BossWave = false;
            BossClock = 100.f;
        }
        TickBossAttack(*BossOutpost, Dt);
    }
    if (Frame == 512)
    {
        ClearAllShips();
        Player->ResetFlightState(FTransform(FVector(-9500, 1000, 0)));
        ObjectiveStations.Add(SpawnFleetShip(TEXT("outpost"), EShipFaction::Terran, FVector(42000, 0, 0), FRotator::ZeroRotator, false));
        for (const double Side : {-1., 1.}) SpawnFleetShip(TEXT("corsair"), EShipFaction::Terran, FVector(-6500, 4000*Side, 0), FRotator(0, 200, 0), false);
        Act = 1;
        ActTime = 6.49f;
        CurrentMission = 9;
        BossMove = EBossMove::None;
    }
    if (Frame > 512 && Frame < 616) UpdateAres(Dt);
    if (Frame == 566) Player->ResetFlightState(FTransform(FVector(-16500, 1000, 0)));
    if (Frame == Frames[ReviewStep])
    {
        RecordReviewShotTelemetry(Names[ReviewStep],TEXT("Parts"));
        FScreenshotRequest::RequestScreenshot(ReviewOutDir / Names[ReviewStep++],false,false);
        if (ReviewStep == UE_ARRAY_COUNT(Names)) --ReviewStep, ReviewFramesLeft = 1000;
    }
    if (Frame == 1006) ReviewStep = UE_ARRAY_COUNT(Names);
}

// The face cam in a cutscene, in both flight views and on the debrief.
void AMissionOneDirector::UpdateCommsReview(float Dt)
{
    struct FShotView { const TCHAR* Name; const TCHAR* Line; int32 Mission; float Time; int32 Scene; };
    static const FShotView Views[] = {
        {TEXT("01_cutscene.png"), TEXT("M01_Intro"), 1, 2.2f, 0}, {TEXT("02_opening.png"), TEXT("M01_Wave2"), 1, .2f, 1},
        {TEXT("03_hostile.png"), TEXT("M01_Wave2"), 1, 2.6f, 1}, {TEXT("04_admiral.png"), TEXT("M11_Wave3"), 11, 1.8f, 1},
        {TEXT("05_wingman.png"), TEXT("M13_Saved"), 13, 1.5f, 2}, {TEXT("06_voss.png"), TEXT("M18_Armada"), 18, 3.4f, 1},
        {TEXT("07_debrief.png"), TEXT("M12_Win"), 12, 2.f, 3},
        {TEXT("07b_victory.png"), TEXT("M10_Win"), 10, 2.f, 3}, {TEXT("07c_victory.png"), TEXT("M11_Win"), 11, 2.f, 3},
        {TEXT("08_crown.png"), nullptr, 18, 6.6f, 4}, {TEXT("09_homeward.png"), nullptr, 18, 11.f, 4},
        {TEXT("10_fleets.png"), nullptr, 18, 15.8f, 4}, {TEXT("11_jump.png"), nullptr, 18, 19.5f, 4}, {TEXT("12_record.png"), nullptr, 18, 32.f, 4},
        {TEXT("13_exile.png"), nullptr, 3, 3.f, 5}, {TEXT("14_exile_flagship.png"), nullptr, 3, 9.5f, 5},
        {TEXT("15_signal.png"), nullptr, 8, 4.f, 5}, {TEXT("16_signal_meridian.png"), nullptr, 8, 11.f, 5},
        {TEXT("17_doubt.png"), nullptr, 13, 3.5f, 5}, {TEXT("18_doubt_end.png"), nullptr, 13, 15.5f, 5},
        {TEXT("19_evening.png"), nullptr, 18, 3.5f, 5}, {TEXT("20_evening_wing.png"), nullptr, 18, 9.5f, 5}, {TEXT("21_evening_end.png"), nullptr, 18, 20.f, 5},
        {TEXT("22_home.png"), nullptr, 19, 3.f, 5}, {TEXT("23_home_end.png"), nullptr, 19, 10.f, 5},
        {TEXT("24_older_war.png"), nullptr, 21, 3.f, 5}, {TEXT("25_older_war_stone.png"), nullptr, 21, 9.f, 5},
        {TEXT("26_gardener.png"), TEXT("M19_Intro"), 19, 2.2f, 0}, {TEXT("27_choir.png"), TEXT("M20_Wake"), 20, 2.2f, 1}
    };
    UCommsSubsystem* Radio = GetWorld()->GetSubsystem<UCommsSubsystem>();
    AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(),0));
    if (ReviewStep >= UE_ARRAY_COUNT(Views) || !Radio || !Player) return FinishSelfReview();
    const FShotView& View = Views[ReviewStep];
    ReviewTimeSum += Dt;
    ReviewFrameCount++;
    const int32 Frame = ReviewFramesLeft++;
    if (View.Scene == 4) // The ending plays through once.
    {
        if (!IsEpilogue())
        {
            StartMission(18);
            SkipIntro();
            EnterEndPhase(EMissionPhase::Victory,TEXT("THE WAR IS OVER"),FString());
            StartEpilogue();
        }
        UpdateEpilogue(Dt);
        if (EpilogueTime < View.Time) return;
        RecordReviewShotTelemetry(View.Name,TEXT("Comms"));
        FScreenshotRequest::RequestScreenshot(ReviewOutDir / View.Name,true,false);
        ReviewStage = ReviewFramesLeft = 0;
        ++ReviewStep;
        return;
    }
    if (View.Scene == 5) // A scene between two chapters.
    {
        if (!IsInterlude() || CurrentMission != View.Mission)
        {
            StartMission(View.Mission);
            StartInterlude();
        }
        UpdateInterlude(Dt);
        if (InterludeTime < View.Time) return;
        RecordReviewShotTelemetry(View.Name,TEXT("Comms"));
        FScreenshotRequest::RequestScreenshot(ReviewOutDir / View.Name,true,false);
        ReviewStage = ReviewFramesLeft = 0;
        ++ReviewStep;
        return;
    }
    if (Frame == 0)
    {
        StartMission(View.Mission);
        if (View.Scene) SkipIntro();
        if (View.Scene == 2) Player->ToggleCameraStyle();
        if (View.Scene == 3) EnterEndPhase(EMissionPhase::Victory,TEXT("APOCALYPSE OUTPOST DESTROYED  —  VICTORY"),TEXT("Distress calls are coming in from the survivors."));
        Radio->Clear();
    }
    if (View.Scene == 3) UpdateEndOrbit(Dt);
    if (Frame == 24) UCommsSubsystem::Say(GetWorld(),View.Line);
    UCommsSubsystem::FView Now;
    if (Radio->GetView(Now) && Now.Time >= View.Time && ReviewStage == 0)
    {
        RecordReviewShotTelemetry(View.Name,TEXT("Comms"));
        FScreenshotRequest::RequestScreenshot(ReviewOutDir / View.Name,true,false);
        ReviewStage = Frame;
    }
    if (Frame > 400 && ReviewStage == 0) return FinishSelfReview();
    if (ReviewStage == 0 || Frame < ReviewStage + 6) return;
    if (View.Scene == 2) Player->ToggleCameraStyle();
    ReviewStage = ReviewFramesLeft = 0;
    ++ReviewStep;
}

// Exercise the real pause state, warning projection and mission end panels.
// Tick frames while paused since world time stands still in the flight guide.
void AMissionOneDirector::UpdateInstrumentReview(float Dt)
{
    static const TCHAR* Captures[] = {
        TEXT("01_incoming.png"), TEXT("02_flight_guide.png"),
        TEXT("03_victory.png"), TEXT("04_defeat.png"), TEXT("05_missions.png"),
        TEXT("06_climb.png"), TEXT("07_dive.png"), TEXT("08_level.png"),TEXT("09_loop.png"),TEXT("10_options.png"),
        TEXT("11_simulation.png"), TEXT("12_endless.png"), TEXT("13_medals.png"), TEXT("14_record.png"), TEXT("15_school.png"), TEXT("16_school_wing.png"), TEXT("17_battle_setup.png"), TEXT("18_battle.png"), TEXT("19_archive.png"), TEXT("20_archive_station.png")
    };
    if (ReviewStep == UE_ARRAY_COUNT(Captures))
    {
        FinishSelfReview();
        return;
    }
    UWorld* World = GetWorld();
    AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(World,0));
    if (!Player) return;
    if (Dt > 0) { ReviewTimeSum += Dt; ++ReviewFrameCount; }
    const int32 Frame = ReviewFramesLeft++;
    if (Frame == 0)
    {
        StartMission(3);
        SkipIntro();
        Player->SetCameraStyle(ECameraStyle::Tactical25D);
        Player->CurrentHull = 48;
        Player->CurrentShield = 37;
        Player->CurrentBoost = 63;
        Player->ApplyPowerup(EPowerupType::DoubleFire);
        Player->BeamAmmo = 13;
        Player->BoltAmmo = 8;
        Player->RocketAmmo = 15;
        Player->ActiveWeaponMode = EPilotWeaponMode::Beam;
        Player->LockNearestHostile();
    }
    if (Frame == 22)
    {
        const FVector Loc = Player->GetActorLocation() + FVector(6500,-7300,0);
        const FVector Velocity(-6400,4350,0);
        if (auto* Missile = World->SpawnActor<AFighterProjectile>(Loc,Velocity.Rotation()))
        {
            Missile->InitProjectile(nullptr,Velocity,FLinearColor(1,.03f,.25f),EShipFaction::Terran,1.f);
            Missile->ConfigureRound(EFlightRound::Seeker,Player);
        }
        Player->FirePrimary();
    }
    if (Frame == 32) UGameplayStatics::SetGamePaused(World,true);
    if (Frame == 41)
    {
        UGameplayStatics::SetGamePaused(World,false);
        EnterEndPhase(EMissionPhase::Victory,TEXT("ALL CLEAR  —  SYSTEM'S EDGE SECURED"),FString());
    }
    if (Frame == 77)
    {
        EnterEndPhase(EMissionPhase::Defeat,TEXT("OBJECTIVES FAILED"),TEXT("All allied ships were lost."));
    }
    if (Frame == 92)
    {
        LoadRecord()->Grades = {{1, TEXT("S")}, {2, TEXT("A")}, {3, TEXT("B")}, {4, TEXT("C")}};
        OpenMissionMenu();
    }
    if (Frame >= 41 && Frame < 92) UpdateEndOrbit(Dt);
    auto Fly = [World](FKey Key, bool Down)
    {
        World->GetFirstPlayerController()->InputKey(
            FInputKeyEventArgs::CreateSimulated(Key,Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f));
    };
    if (Frame == 102)
    {
        CloseMissionMenu(true);
        SkipIntro();
        Fly(EKeys::E,true);
        Fly(EKeys::W,true);
    }
    if (Frame == 135)
    {
        Fly(EKeys::E,false);
        Fly(EKeys::Q,true);
        Player->SetCameraStyle(ECameraStyle::ActionChase);
        Player->ReviewCursor = FVector2D(.5,.4);
    }
    if (Frame == 188)
    {
        Fly(EKeys::Q,false);
        Fly(EKeys::W,false);
        Fly(EKeys::SpaceBar,true);
    }
    if (Frame == 237) Fly(EKeys::SpaceBar,false);
    if (Frame == 280) Fly(EKeys::X,true);
    if (Frame == 284) Fly(EKeys::X,false);
    if (Frame == 300)
        if (auto* Menu = USpaceMenuSubsystem::Get(World)) Menu->OpenPauseMenu(EPauseMenuTab::Options);
    if (Frame == 314)
    {
        if (auto* Menu = USpaceMenuSubsystem::Get(World)) Menu->ClosePauseMenu();
        EndlessRecord = NewObject<UEndlessRecord>(this);
        for (int32 I = 1; I <= 9; ++I) LoadRecord()->Grades.Add(I, I % 3 ? TEXT("A") : TEXT("S"));
        LoadRecord()->Hull = TEXT("talon");
        for (const int32 Wave : {14, 11, 8})
        {
            FEndlessRun& Run = EndlessRecord->Runs.AddDefaulted_GetRef();
            Run.Wave = Wave;
            Run.Score = Wave*Wave*640 + 1250;
            Run.Difficulty = TEXT("HARD");
        }
        OpenMissionMenu();
        MissionSelection = MissionMenu::Endless;
        if (auto* Menu = USpaceMenuSubsystem::Get(World)) Menu->SetReadability(true, true);
    }
    if (Frame == 326)
    {
        if (auto* Menu = USpaceMenuSubsystem::Get(World)) Menu->SetReadability(false, false);
        CloseMissionMenu(true);
        SkipIntro();
        EndlessWave = 8;
        ClearAllShips();
        StartEndlessWave();
        Player->SetCameraStyle(ECameraStyle::Tactical25D);
    }
    if (Frame == 516)
    {
        Player->Heat = .8f;
        Player->ChargedShots = 4;
        Player->CurrentHull = Player->MaxHull;
        Player->FirePrimary();
    }
    if (Frame == 515)
        if (auto* Menu = USpaceMenuSubsystem::Get(World)) Menu->SetReadability(true, true);
    if (Frame == 522)
    {
        if (auto* Menu = USpaceMenuSubsystem::Get(World)) Menu->SetReadability(false, false);
        UCampaignRecord& Record = *LoadRecord();
        Record.Destroyed = {{TEXT("dart"), 96}, {TEXT("hornet"), 71}, {TEXT("corsair"), 44}, {TEXT("haven"), 14}, {TEXT("bastion"), 8}};
        Record.Battles = 31; Record.Victories = 24; Record.ShipsLost = 5; Record.BonusGoals = 10; Record.PartsBroken = 46;
        Record.AceWins = 3; Record.BestChain = 9; Record.FlightSeconds = 9420.f;
        Record.Medals = {TEXT("home"), TEXT("ace"), TEXT("breaker"), TEXT("chain"), TEXT("untouched"), TEXT("peace")};
        EnterEndPhase(EMissionPhase::Victory,TEXT("ALL CLEAR  —  THE LANTERN STILL BURNS"),FString());
        NewMedals = {4, 7, 12};
    }
    if (Frame == 534)
        if (auto* Menu = USpaceMenuSubsystem::Get(World)) Menu->OpenPauseMenu(EPauseMenuTab::Career);
    if (Frame == 560)
    {
        if (auto* Menu = USpaceMenuSubsystem::Get(World)) Menu->ClosePauseMenu();
        StartMission(MissionMenu::School);
        SkipIntro();
        StartLesson(FlightSchool::EStep::Gunnery);
    }
    if (Frame == 640) StartLesson(FlightSchool::EStep::Orders);
    if (Frame == 730)
    {
        OpenMissionMenu();
        MissionSelection = MissionMenu::Custom;
        LoadBattle()->Values = {7, 3, 4, 2, 4, 2, 1};
        bBattleSetup = true;
        BattleRow = 3;
    }
    if (Frame == 744)
    {
        CloseMissionMenu(true);
        SkipIntro();
    }
    if (Frame == 992 || Frame == 1032)
    {
        if (!MissionSelection) OpenMissionMenu();
        ShowMenuPage(MissionMenu::EPage::Ships);
        Archive.Index = Frame == 992 ? 50 : 57;
        if (auto* Menu = USpaceMenuSubsystem::Get(World)) Menu->SetReadability(Frame == 1032, Frame == 1032);
    }
    if (MenuPage == MissionMenu::EPage::Ships) PoseArchive(Dt);
    if (Frame > 560 && Frame < 991 && !MissionSelection && Frame != 640) UpdateCombat(Dt);
    static const int32 Frames[] = {27,36,71,87,97,131,187,276,294,310,322,520,532,544,630,720,738,990,1030,1070};
    static_assert(UE_ARRAY_COUNT(Frames) == UE_ARRAY_COUNT(Captures));
    if (Frame == Frames[ReviewStep])
    {
        const FString Name = Captures[ReviewStep++];
        RecordReviewShotTelemetry(Name,TEXT("Instruments"));
        FScreenshotRequest::RequestScreenshot(ReviewOutDir / Name,false,false);
        if (ReviewStep == UE_ARRAY_COUNT(Captures)) ReviewFramesLeft = 5;
    }
}

// Inspection only. Fit nine silhouettes to equal cells, then force both
// imported LODs. This is separate from the true-scale comparison map.
void AMissionOneDirector::UpdateFleetReview(float Dt)
{
    static const TCHAR* Views[] = { TEXT("overhead"),TEXT("quarter"),TEXT("belly"),TEXT("rear") };
    static const FRotator Rotations[] = {
        {0,90,0}, {24,63,-38}, {0,90,180}, {-77,0,0}
    };
    struct FPair
    {
        const TCHAR* Terran;
        const TCHAR* Katuri;
    };
    static const FPair Pairs[] = {
        {TEXT("kestrel"),TEXT("vesper")}, {TEXT("bulwark"),TEXT("scarab")},
        {TEXT("lancer"),TEXT("manta")}, {TEXT("haven"),TEXT("chrysalis")},
        {TEXT("outpost"),TEXT("starbase")}, {TEXT("fortress"),TEXT("citadel")}
    };
    constexpr int32 PageSize = 9;
    constexpr int32 ViewCount = UE_ARRAY_COUNT(Views);
    const auto& Catalog = FShipCatalog::GetAll();
    const int32 Pages = FMath::DivideAndRoundUp(Catalog.Num(),PageSize);
    const int32 GridCount = Pages*2*ViewCount;
    if (ReviewStep >= GridCount+2*UE_ARRAY_COUNT(Pairs))
    {
        FinishSelfReview();
        return;
    }
    const bool bGrid = ReviewStep < GridCount;
    const bool bTactical = !bGrid && (ReviewStep-GridCount)%2 == 1;
    const int32 Page = ReviewStep/(2*ViewCount);
    const int32 Lod = (ReviewStep/ViewCount)%2;
    const int32 View = ReviewStep%ViewCount;
    const int32 Pair = (ReviewStep-GridCount)/2;
    const TCHAR* Label = bGrid ? Views[View] : (bTactical ? TEXT("tactical") : TEXT("detail"));
    UWorld* World = GetWorld();
    APlayerController* PC = World->GetFirstPlayerController();
    if (!PC || !CutsceneCamera) return;
    ReviewTimeSum += Dt;
    ReviewFrameCount++;

    if (ReviewStage == 0)
    {
        ClearAllShips();
        if (AHUD* HUD = PC->GetHUD()) HUD->bShowHUD = false;
        if (APawn* Player = PC->GetPawn()) Player->SetActorHiddenInGame(true);
        for (TActorIterator<ASpaceEnvironment> It(World); It; ++It)
        {
            It->SetActorHiddenInGame(bGrid);
            if (ReviewStep == GridCount) It->SetSectorVisuals(3);
        }
        PC->SetViewTarget(CutsceneCamera);
        PC->PlayerCameraManager->SetGameCameraCutThisFrame();
        if (bGrid)
        {
            CutsceneCamera->GetCameraComponent()->SetFieldOfView(15);
            CutsceneCamera->SetActorLocationAndRotation(FVector(0,0,85000),FRotator(-90,0,0));
            for (int32 I=0; I<PageSize && Page*PageSize+I<Catalog.Num(); ++I)
            {
                const FShipSpec& Spec = Catalog[Page*PageSize+I];
                const FVector Center((1-I/3)*4150,(I%3-1)*7350+(View == 3 ? 0 : 375),0);
                auto* Ship = SpawnFleetShip(Spec.Key,Spec.Faction,Center,FRotator::ZeroRotator,true);
                if (!ensure(Ship && Ship->HullMesh->GetStaticMesh())) continue;
                Ship->SetActorTickEnabled(false);
                Ship->SetActorEnableCollision(false);
                auto* Hull = Ship->HullMesh.Get();
                UStaticMesh* Mesh = Hull->GetStaticMesh();
                const FTransform Orientation(Rotations[View]);
                const FBox Bounds = Mesh->GetBoundingBox().TransformBy(Orientation);
                const FVector Size = Bounds.GetSize();
                const double Scale = FMath::Min(2950./Size.X,4060./Size.Y);
                Hull->SetWorldTransform(FTransform(Rotations[View],Center-Bounds.GetCenter()*Scale,FVector(Scale)));
                Hull->SetForcedLodModel(Lod+1);
                Hull->PrestreamTextures(4.f,true);
                if (!Lod && !View)
                {
                    ensureMsgf(Mesh->GetNumLODs() >= 2,TEXT("Missing fleet LOD for %s"),*Spec.Key.ToString());
                    UE_LOG(LogTemp, Display, TEXT("Inspect hull %s  LODs=%d  finish=%s"),*Spec.Key.ToString(),
                           Mesh->GetNumLODs(),*GetNameSafe(Hull->GetMaterial(0)));
                }
            }
            ReviewFramesLeft = View ? 5 : 12;
        }
        else
        {
            // Restore the in-game scale and automatic LOD selection. Compare
            // the same pair under close inspection and from the pilot's
            // default tactical camera distance, field of view and pitch.
            const FPair& Keys = Pairs[Pair];
            auto* Left = SpawnFleetShip(Keys.Terran,EShipFaction::Terran,FVector::ZeroVector,FRotator(0,55,0),true);
            auto* Right = SpawnFleetShip(Keys.Katuri,EShipFaction::Katuri,FVector::ZeroVector,FRotator(0,-53,0),true);
            if (!ensure(Left && Right)) return;
            const float Span = FMath::Max(Left->GetShipLengthCm(),Right->GetShipLengthCm());
            const float Separation = bTactical ? FMath::Max(5300.f,Span*.92f) : Span*.70f;
            for (AAIShip* Ship : {Left,Right})
            {
                Ship->SetActorTickEnabled(false);
                Ship->SetActorEnableCollision(false);
                Ship->SetActorLocation(FVector(0,Ship == Left ? -Separation : Separation,0));
                Ship->HullMesh->PrestreamTextures(4.f,true);
            }
            const FRotator Angle(bTactical ? -66.f : -34.f,0,0);
            const float Distance = bTactical ? 40500.f : Span*(Pair < 4 ? 4.12f : 3.65f);
            CutsceneCamera->GetCameraComponent()->SetFieldOfView(bTactical ? 62 : 46);
            CutsceneCamera->SetActorLocationAndRotation(-Angle.Vector()*Distance,Angle);
            ReviewFramesLeft = 14;
        }
        ReviewStage = 1;
    }
    if (--ReviewFramesLeft <= 0)
    {
        const FString Name = bGrid
            ? FString::Printf(TEXT("fleet_%d_lod%d_%s.png"),Page+1,Lod,Label)
            : FString::Printf(TEXT("pair_%d_%s.png"),Pair+1,Label);
        RecordReviewShotTelemetry(Name,Label);
        FScreenshotRequest::RequestScreenshot(ReviewOutDir / Name,false,false);
        ++ReviewStep;
        ReviewStage = 0;
    }
}
