#include "MissionOneDirector.h"

#include "Camera/CameraActor.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "FighterProjectile.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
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
        TEXT("12_afterburner.png")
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
        const bool bPilot = ReviewStep <= 5 || ReviewStep == 11;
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
            if (ReviewStep < 4)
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
                SpawnFleetShip(TEXT("vesper"), EShipFaction::Katuri, FVector::ZeroVector, FRotator(0,43,0), true);
                ASpaceEffectActor::SpawnShieldRipple(World, FVector::ZeroVector, FLinearColor(.03f,.63f,1.f), 1.65f);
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
        static const int32 Delays[] = {5,4,4,5,5,14,3,6,19,18,8,24};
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

// Exercise the real pause state, warning projection and mission end panels.
// Tick frames while paused since world time stands still in the flight guide.
void AMissionOneDirector::UpdateInstrumentReview(float Dt)
{
    static const TCHAR* Captures[] = {
        TEXT("01_incoming.png"), TEXT("02_flight_guide.png"),
        TEXT("03_victory.png"), TEXT("04_defeat.png")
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
    if (Frame >= 41) UpdateEndOrbit(Dt);
    static const int32 Frames[] = {27,36,71,87};
    static_assert(UE_ARRAY_COUNT(Frames) == UE_ARRAY_COUNT(Captures));
    if (Frame == Frames[ReviewStep])
    {
        const FString Name = Captures[ReviewStep++];
        RecordReviewShotTelemetry(Name,TEXT("Instruments"));
        FScreenshotRequest::RequestScreenshot(ReviewOutDir / Name,false,false);
        if (ReviewStep == UE_ARRAY_COUNT(Captures)) ReviewFramesLeft = 5;
    }
}
