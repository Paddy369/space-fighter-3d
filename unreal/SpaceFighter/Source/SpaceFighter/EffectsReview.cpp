#include "MissionOneDirector.h"

#include "AIShip.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "FighterProjectile.h"
#include "GameFramework/HUD.h"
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

// Exercise the real pause state, warning projection and mission end panels.
// Tick frames while paused since world time stands still in the flight guide.
void AMissionOneDirector::UpdateInstrumentReview(float Dt)
{
    static const TCHAR* Captures[] = {
        TEXT("01_incoming.png"), TEXT("02_flight_guide.png"),
        TEXT("03_victory.png"), TEXT("04_defeat.png"), TEXT("05_missions.png"),
        TEXT("06_climb.png"), TEXT("07_dive.png"), TEXT("08_level.png"),TEXT("09_loop.png")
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
    if (Frame == 92) OpenMissionMenu();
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
    if (Frame == 179)
    {
        Fly(EKeys::Q,false);
        Fly(EKeys::W,false);
        Fly(EKeys::SpaceBar,true);
    }
    if (Frame == 237) Fly(EKeys::SpaceBar,false);
    if (Frame == 280) Fly(EKeys::X,true);
    if (Frame == 284) Fly(EKeys::X,false);
    static const int32 Frames[] = {27,36,71,87,97,131,178,276,294};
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
