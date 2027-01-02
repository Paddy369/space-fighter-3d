#include "MissionOneDirector.h"

#if WITH_EDITOR
#include "AIShip.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "FighterProjectile.h"
#include "FleetCommand.h"
#include "Career.h"
#include "FlightCombat.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "MissionMenu.h"
#include "FleetCheckpoint.h"
#include "PilotHulls.h"
#include "PilotRefits.h"
#include "Gamepad.h"
#include "Hazards.h"
#include "SafeSave.h"
#include "CustomBattle.h"
#include "Camera/CameraComponent.h"
#include "GameConfig.h"
#include "SpacePowerup.h"
#include "UnrealClient.h"

// Shoot a Haven apart: the guns fall silent, the drives lose power and the bay stays shut.
const TCHAR* AMissionOneDirector::CheckParts()
{
    AAIShip* Haven = SpawnFleetShip(TEXT("haven"), EShipFaction::Terran, FVector(0, 300000, 0), FRotator(0, 40, 0), false);
    if (!Haven || Haven->GetParts().Num() < 5) return TEXT("large hull has no breakable parts");
    FHitResult Hit;
    Hit.ImpactPoint = Haven->PartLocation(Haven->GetParts()[0]);
    const float Blow = Haven->MaxHull*.02f;
    auto Strike = [&]{ UGameplayStatics::ApplyPointDamage(Haven, Blow, FVector::ForwardVector, Hit, nullptr, this, nullptr); };
    Strike();
    if (Haven->GetParts()[0].Health < 1.f) return TEXT("a part broke through the shield");
    for (EShipPart Kind : {EShipPart::Gun, EShipPart::Drive, EShipPart::Bay})
    {
        for (const FShipPart& Part : Haven->GetParts())
        {
            if (Part.Kind != Kind) continue;
            Hit.ImpactPoint = Haven->PartLocation(Part);
            for (int32 I = 0; I < 40 && Part.Health > 0.f; ++I)
            {
                Haven->CurrentShield = 0.f;
                Haven->CurrentHull = Haven->MaxHull;
                Strike();
            }
        }
        if (Haven->PartsLeft(Kind) > 0.f) return TEXT("a ship part survived its share of damage");
    }
    if (Haven->WeaponSockets.Num() || Haven->BaySockets.Num() || Haven->bDestroyed) return TEXT("broken parts still work");
    Haven->Destroy();

    // A shockwave hits at its own height and passes under a pilot who climbs.
    if (auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
    {
        const FVector Base(0, -420000, 0);
        AAIShip* Boss = SpawnFleetShip(TEXT("bastion"), EShipFaction::Terran, Base, FRotator::ZeroRotator, false);
        const FTransform Start = Pilot->GetActorTransform();
        for (const float Height : {0.f, 3000.f})
        {
            Pilot->SetActorLocation(Base + FVector(12000, 0, Height));
            Pilot->CurrentShield = Pilot->MaxShield;
            Pilot->CurrentHull = Pilot->MaxHull;
            Boss->CurrentHull = Boss->MaxHull*.2f;
            BossMove = EBossMove::None;
            BossWave = false;
            BossClock = 100.f;
            for (int32 I = 0; I < 90; ++I) TickBossAttack(*Boss, .033f);
            const bool bHurt = Pilot->CurrentShield < Pilot->MaxShield;
            if (bHurt != (Height == 0.f)) return TEXT("a shockwave ignored the height of the pilot");
        }
        Pilot->SetActorTransform(Start);
        Pilot->CurrentShield = Pilot->MaxShield;
        BossMove = EBossMove::None;
        BossClock = 0.f;
        Boss->Destroy();
    }

    // A damaged save falls back to its copy, and two damaged files read as no save.
    {
        const FString Slot = FleetSlotPrefix + TEXT("Damage");
        UCampaignRecord* Saved = NewObject<UCampaignRecord>();
        Saved->Hull = TEXT("mite");
        TArray<uint8> Broken;
        if (!SafeSave::Write(Saved, Slot) || !UGameplayStatics::LoadDataFromSlot(Broken, Slot, 0)) return TEXT("a save could not be written");
        Broken.Last() ^= 0xFF;
        UGameplayStatics::SaveDataToSlot(Broken, Slot, 0);
        const UCampaignRecord* Back = SafeSave::Read<UCampaignRecord>(Slot);
        if (!Back || Back->Hull != TEXT("mite")) return TEXT("a damaged save did not fall back to its copy");
        Broken.SetNum(6);
        UGameplayStatics::SaveDataToSlot(Broken, Slot + TEXT("_Copy"), 0);
        if (SafeSave::Read(Slot)) return TEXT("a damaged save was accepted");
        // A save from before the checksum.
        UGameplayStatics::SaveGameToSlot(Saved, Slot, 0);
        if (!SafeSave::Read<UCampaignRecord>(Slot)) return TEXT("an older save was not read");
    }

    // A shot mine hurts the Terrans beside it, and a storm empties the shields of both sides.
    const FVector Site(0, -360000, 0);
    AAIShip* Victim = SpawnFleetShip(TEXT("halberd"), EShipFaction::Terran, Site + FVector(3000, 0, 0), FRotator::ZeroRotator, false);
    AAIShip* Friend = SpawnFleetShip(TEXT("sickle"), EShipFaction::Katuri, Site + FVector(0, 60000, 0), FRotator::ZeroRotator, false);
    auto* Mine = GetWorld()->SpawnActor<ASpaceMine>(Site, FRotator::ZeroRotator);
    auto* Storm = GetWorld()->SpawnActor<AIonStorm>(Site + FVector(0, 60000, 0), FRotator::ZeroRotator);
    Storm->Init(15000.f, FVector::ZeroVector);
    UGameplayStatics::ApplyDamage(Mine, 5.f, nullptr, this, nullptr);
    Mine->Tick(.2f);
    const float Before = Friend->CurrentShield;
    Storm->Tick(.5f);
    if (Victim->CurrentShield >= Victim->MaxShield) return TEXT("a mine did not hurt the ship beside it");
    if (Friend->CurrentShield > Before - 20.f) return TEXT("a storm did not drain shields");
    Storm->Destroy();
    Victim->Destroy();
    Friend->Destroy();

    AAIShip* Rook = SpawnAce(FVector(0, -300000, 0), 400.f, 0.f, true);
    if (!Rook || Rook->AcquireTarget() != UGameplayStatics::GetPlayerPawn(GetWorld(), 0)) return TEXT("the ace ignored the pilot");
    UGameplayStatics::ApplyDamage(Rook, Rook->MaxHull*2.f, nullptr, this, nullptr);
    if (Rook->CurrentHull < Rook->MaxHull*.85f) return TEXT("one hit ended the duel with the ace");
    Rook->CurrentHull = Rook->MaxHull*.31f;
    UGameplayStatics::ApplyDamage(Rook, Rook->MaxHull*2.f, nullptr, this, nullptr);
    if (Rook->bDestroyed || !Rook->bWarpingOut) return TEXT("a beaten ace did not flee");
    Rook->Destroy();
    return nullptr;
}

// Run the real timelines and weapon sweeps across Missions 1-12 plus C1-C10 unit/physics fixtures.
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
        const TArray<float> Times = CurrentMission >= 13 ? TArray<float>{2.f, 7.5f, 12.5f, 22.f, 30.f, 40.f, 52.f, 66.f, 80.f, 95.f, 110.f} : CurrentMission == 1 ? TArray<float>{5.65f, 8.f, 15.f, 21.f, 27.f, 30.f, 33.65f, 36.f, 42.f, 46.f, 51.f, 64.f, 68.f, 84.f}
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
    // M12 to M18 run through several phases. Allow the extra
    // combat time only while the pilot and fleet are still making progress.
    if (Phase == EMissionPhase::IntroCutscene || Kills != LastReviewKills)
    {
        LastReviewKillTime = ReviewTimeSum;
        LastReviewKills = Kills;
    }
    const bool bArmada = CurrentMission >= 12 && ReviewStage == 0;
    if (!Player || ReviewTimeSum > (bArmada ? 360.f : 240.f) ||
        (bArmada && ReviewTimeSum-LastReviewKillTime > 60.f))
        return Fail(TEXT("missing player or stalled mission"));

    auto BeginControls = [this, Player]()
    {
        ReviewStage = 6;
        ReviewFramesLeft = 0;
        ReviewTimeSum = 0.f;
        Player->ResetFlightState(FTransform::Identity);
        Player->SetCameraStyle(ECameraStyle::ActionChase);
    };
    auto BeginModes = [this]
    {
        ReviewStage = 20;
        ReviewFramesLeft = 0;
        ReviewTimeSum = 0.f;
    };
    auto BeginDuel = [this, &Fail]()
    {
            ReviewStage = 5;
            ReviewFramesLeft = 0;
            ReviewTimeSum = 0.f;
            LastReviewKillTime = 0.f;
            // Far from the pilot, head-on, and tough enough to outlast the check.
            for (const bool bFriend : {true, false})
            {
                auto* Ship = SpawnFleetShip(bFriend ? TEXT("mite") : TEXT("kestrel"), bFriend ? EShipFaction::Katuri : EShipFaction::Terran,
                    FVector(bFriend ? -14000 : 14000, 200000, 0), FRotator(0, bFriend ? 0 : 180, 0), false);
                if (!Ship) return Fail(TEXT("could not spawn duel"));
                Ship->CurrentHull = Ship->MaxHull = 1e6f;
                Ship->CurrentShield = Ship->MaxShield = 0.f; // Count every hit.
                Ship->SetActorTickEnabled(true);
            }
    };
    // -FlightOnly=12 flies one mission with a typical returning fleet, for balance sampling.
    static int32 OnlyMission = 0;
    if (!OnlyMission && FParse::Value(FCommandLine::Get(), TEXT("FlightOnly="), OnlyMission))
    {
        OnlyMission = FMath::Clamp(OnlyMission, 1, int32(MissionMenu::Total));
        static const FName Mix[] = {"mite", "scarab", "talon", "mite", "sickle", "manta", "scarab", "nautilus"};
        TArray<FName>& Roster = Checkpoints.FindOrAdd(OnlyMission);
        Roster.Reset();
        int32 Veterans = OnlyMission > MissionMenu::Count ? 0 : (OnlyMission - 1)*4; // -FlightVeterans=0 samples a fresh start.
        FParse::Value(FCommandLine::Get(), TEXT("FlightVeterans="), Veterans);
        for (int32 I = 0; I < Veterans; ++I) Roster.Add(Mix[I % UE_ARRAY_COUNT(Mix)]);
        ExpectedVeterans = Roster.Num();
        // A returning fleet comes with the refits chosen on the way.
        TArray<FName>& Fitted = Refits.FindOrAdd(OnlyMission);
        Fitted.Reset();
        for (int32 I = 1; Veterans && I < OnlyMission; ++I)
            if (const auto Choice = PilotRefits::Offer(I, Fitted); Choice.Num()) Fitted.Add(PilotRefits::All[Choice[0]].Key);
        ReviewTimeSum = 0.f;
        FString Hull; // -FlightHull=mite flies another ship.
        if (FParse::Value(FCommandLine::Get(), TEXT("FlightHull="), Hull))
        {
            for (int32 I = 1; I <= MissionMenu::Count; ++I) LoadRecord()->Grades.Add(I, TEXT("A"));
            LoadRecord()->Hull = *Hull;
        }
        if (OnlyMission == MissionMenu::School) return BeginModes();
        // -FlightBattle=7,4,3,3,5,2,1 sets the rows of a custom battle with -FlightOnly=21.
        if (FString Rows; FParse::Value(FCommandLine::Get(), TEXT("FlightBattle="), Rows, false))
        {
            TArray<FString> Values;
            Rows.ParseIntoArray(Values, TEXT(","));
            for (int32 I = 0; I < Values.Num() && I < LoadBattle()->Values.Num(); ++I) Battle->Values[I] = FCString::Atoi(*Values[I]);
            Battle->Repair();
        }
        StartMission(OnlyMission);
        return;
    }
    static const bool bFixturesOnly = FParse::Param(FCommandLine::Get(), TEXT("FlightFixtures"));
    if (bFixturesOnly && ReviewStage == 0)
    {
        if (Phase == EMissionPhase::IntroCutscene) return SkipIntro();
        ClearAllShips();
        BeginDuel();
        return;
    }

    if (ReviewStage == 3)
    {
        APlayerController* PC = GetWorld()->GetFirstPlayerController();
        const float Height = Player->GetActorLocation().Z;
        const float Ceiling = FlightCombat::GetPilotAltitude() - 200.f;
        auto CrossPlane = [&](float ZHeight = 0.f)
        {
            const FVector Start(-26000, 0, ZHeight);
            auto* Shot = GetWorld()->SpawnActor<AFighterProjectile>(Start, FRotator::ZeroRotator);
            Shot->InitProjectile(nullptr, FVector(10000,0,0), FLinearColor::Red, EShipFaction::Terran, 10.f);
            Shot->ConfigureRound(EFlightRound::Pulse, nullptr);
        };
        auto Key = [PC](FKey Button, bool Down)
        {
            PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, Down ? IE_Pressed : IE_Released, Down ? 1.f : 0.f));
        };
        if (FMath::Abs(Height) > FlightCombat::GetPilotAltitude() + .1f)
            return Fail(TEXT("pilot exceeded altitude limit"));
        if (ReviewFramesLeft == 0)
        {
            // Verify 3D hull overlap lets a pilot fly cleanly under a capital hull without phantom collision.
            const FVector CapExt(5400.f, 2200.f, 950.f);
            const FVector PilotExt(800.f, 650.f, 180.f);
            if (FlightCombat::HullsOverlap3D(FVector(0, 0, 0), 0.f, CapExt, FVector(0, 0, -2000.f), PilotExt))
                return Fail(TEXT("fly-under below capital hull falsely registered collision"));
            if (!FlightCombat::HullsOverlap3D(FVector(0, 0, 0), 0.f, CapExt, FVector(3000.f, 0, 0), PilotExt))
                return Fail(TEXT("same-plane hull contact failed to register collision"));

            if (const TCHAR* Broken = CheckParts()) return Fail(Broken);
            if (const TCHAR* Broken = CheckRockContact()) return Fail(Broken);
            if (const TCHAR* Broken = CheckElites()) return Fail(Broken);

            // A ship ahead must outrank a closer one behind the pilot.
            const FVector Here = Player->GetActorLocation();
            AAIShip* Ahead = SpawnFleetShip(TEXT("dart"), EShipFaction::Terran, Here + FVector(20000, 2000, 0), FRotator::ZeroRotator, false);
            AAIShip* Behind = SpawnFleetShip(TEXT("dart"), EShipFaction::Terran, Here + FVector(-9000, 0, 0), FRotator::ZeroRotator, false);
            Player->bHasMouseAim = false;
            if (!Ahead || !Behind || Player->TargetScore(*Ahead) >= Player->TargetScore(*Behind))
                return Fail(TEXT("target ranking ignored the line of sight"));
            Ahead->Destroy();
            Behind->Destroy();

            Player->EnsureValidTarget();
            Key(EKeys::Tab, true);
            Key(EKeys::E, true);
            CrossPlane(0.f);
            ++ReviewFramesLeft;
        }
        if (ReviewFramesLeft == 1 && ReviewTimeSum > 1.2f)
        {
            const AAIShip* NearestHostile = HostileShips.IsValidIndex(1) ? HostileShips[1].Get() : nullptr;
            const AAIShip* SecondHostile = HostileShips.IsValidIndex(0) ? HostileShips[0].Get() : nullptr;
            if (!NearestHostile || !SecondHostile || Player->GetLockedTarget() != SecondHostile)
                return Fail(TEXT("Tab failed to cycle to next nearest enemy"));
            Key(EKeys::Tab, false);
            if (Height < Ceiling || Player->CurrentShield < Player->MaxShield) return Fail(TEXT("climb dodge failed"));
            Key(EKeys::E, false);
            ++ReviewFramesLeft;
        }
        if (ReviewFramesLeft == 2 && ReviewTimeSum > 1.85f)
        {
            if (FlightCombat::GetAutoReturnToPlane())
            {
                if (Height < 600 || Height > Ceiling*.7f) return Fail(TEXT("release did not ease toward centre"));
            }
            else
            {
                if (Height < Ceiling) return Fail(TEXT("pilot failed to hold climb altitude on release"));
            }
            Key(EKeys::Q, true);
            ++ReviewFramesLeft;
        }
        if (ReviewFramesLeft == 3 && ReviewTimeSum > 3.2f)
        {
            // Fire the plane-level shot once the pilot has dived below Z=0 so crossing the plane does not intercept it.
            CrossPlane(0.f);
            ++ReviewFramesLeft;
        }
        if (ReviewFramesLeft == 4 && ReviewTimeSum > 4.2f)
        {
            if (Height > -Ceiling || Player->CurrentShield < Player->MaxShield) return Fail(TEXT("dive dodge failed"));
            Key(EKeys::Q, false);
            ++ReviewFramesLeft;
        }
        if (ReviewFramesLeft == 5 && ReviewTimeSum > 4.85f)
        {
            if (!FlightCombat::GetAutoReturnToPlane())
            {
                if (Height > -Ceiling) return Fail(TEXT("pilot failed to hold dive altitude on release"));
            }
            CrossPlane(Height);
            ++ReviewFramesLeft;
        }
        if (ReviewFramesLeft == 6)
        {
            if (ReviewTimeSum < 5.9f) return;
            if (Player->CurrentShield >= Player->MaxShield) return Fail(TEXT("held-altitude control shot missed"));
            Player->FlipStartYaw = Player->GetActorRotation().Yaw;
            Key(EKeys::X, true);
            ++ReviewFramesLeft;
            return;
        }
        if (ReviewFramesLeft == 7)
        {
            // Inverted near the top of the loop, with the actor still inside its altitude band.
            if (ReviewTimeSum < 6.45f) return;
            if (!Player->IsFlipping() || Player->HullMesh->GetUpVector().Z > .3 || Player->HullMesh->GetRelativeLocation().Size() < 400)
                return Fail(TEXT("loop reversal did not pitch the hull over"));
            Key(EKeys::X, false);
            ++ReviewFramesLeft;
            return;
        }
        if (ReviewTimeSum < 7.2f) return;
        if (Player->IsFlipping() || !Player->HullMesh->GetRelativeLocation().IsNearlyZero(.1) || Player->HullMesh->GetUpVector().Z < .8 ||
            FMath::Abs(FMath::FindDeltaAngleDegrees(Player->FlipStartYaw + 180.f, float(Player->GetActorRotation().Yaw))) > 2.f ||
            FVector::DotProduct(Player->Velocity, Player->GetActorForwardVector()) < 1500.)
            return Fail(TEXT("loop reversal did not leave upright on the opposite heading"));
        UE_LOG(LogTemp, Display, TEXT("FlightCheck climb, hold, dive, fly-under collision, control hit and loop reversal passed"));
        ReviewStage = 4;
        ReviewFramesLeft = 0;
        ReviewTimeSum = 0.f;
        Player->ResetFlightState(FTransform::Identity);
        if (auto* Gunner = SpawnFleetShip(TEXT("twinboom"), EShipFaction::Terran, FVector(33000, 0, 0), FRotator(0, 180, 0), false))
            Gunner->SetActorTickEnabled(true);
        return;
    }

    // A Twinboom must keep its beams on a pilot who climbs after the shot starts.
    if (ReviewStage == 4)
    {
        APlayerController* PC = GetWorld()->GetFirstPlayerController();
        auto Climb = [PC](bool Down)
        {
            PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::E, Down ? IE_Pressed : IE_Released, Down ? 1.f : 0.f));
        };
        // Count contacts instead of distance: a beam that lands stops short of the hull centre.
        int32 Beams = 0, Hits = 0;
        for (TActorIterator<AFighterProjectile> It(GetWorld()); It; ++It)
            if (It->GetStyle() == EShotStyle::TwinLaser)
            {
                ++Beams;
                Hits += It->GetBeamVictim() == Player;
            }
        if (ReviewFramesLeft == 0)
        {
            if (ReviewTimeSum > 12.f) return Fail(TEXT("Twinboom never fired at the pilot"));
            if (!Beams) return;
            Climb(true);
            ReviewTimeSum = 0.f;
            ++ReviewFramesLeft;
        }
        if (ReviewTimeSum < 2.f) return;
        Climb(false);
        if (Player->GetActorLocation().Z < 3000. || !Hits) return Fail(TEXT("Twinboom beams lost a climbing pilot"));
        UE_LOG(LogTemp, Display, TEXT("FlightCheck Twinboom tracking passed, %d of %d beams on a climbing pilot"), Hits, Beams);
        ClearAllShips();
        BeginDuel();
        return;
    }

    // Fighters must turn back into the fight after a pass, never sail on apart.
    if (ReviewStage == 5)
    {
        const AAIShip* A = AlliedShips.Num() ? AlliedShips.Last().Get() : nullptr;
        const AAIShip* B = HostileShips.Num() ? HostileShips.Last().Get() : nullptr;
        if (!A || !B) return Fail(TEXT("duel lost a ship"));
        const double Gap = FVector::Dist2D(A->GetActorLocation(), B->GetActorLocation());
        static double Closest = 0.;
        if (ReviewTimeSum <= Dt*1.5f) Closest = Gap;
        Closest = FMath::Min(Closest, Gap);
        if (Gap < A->HoldDistance(B) + 4500.) ReviewFramesLeft = 1;
        if (ReviewFramesLeft) LastReviewKillTime = FMath::Max(LastReviewKillTime, float(Gap));
        if (ReviewTimeSum < 25.f) return;
        // A streak of misses may take longer, but the pair has to stay together.
        const bool bBothHit = A->CurrentHull < A->MaxHull && B->CurrentHull < B->MaxHull;
        if (!bBothHit && LastReviewKillTime <= 18000.f && ReviewTimeSum < 45.f) return;
        if (!ReviewFramesLeft || LastReviewKillTime > 18000.f || A->CurrentHull >= A->MaxHull || B->CurrentHull >= B->MaxHull)
            return Fail(*FString::Printf(TEXT("fighters drifted apart or never landed a hit (gap %.0f to %.0f cm, damage %.0f and %.0f)"),
                Closest, LastReviewKillTime, A->MaxHull - A->CurrentHull, B->MaxHull - B->CurrentHull));
        if (Closest < A->HoldDistance(B)*.85)
            return Fail(*FString::Printf(TEXT("fighters closed inside their standoff (%.0f cm)"), Closest));
        UE_LOG(LogTemp, Display, TEXT("FlightCheck dogfight passed, gap %.0f to %.0f cm, damage %.0f and %.0f"), Closest, LastReviewKillTime,
            A->MaxHull - A->CurrentHull, B->MaxHull - B->CurrentHull);
        ClearAllShips();
        BeginControls();
        return;
    }

    // The slide keys must leave the aim alone, and chase flight must follow the crosshair.
    if (ReviewStage == 6)
    {
        APlayerController* PC = GetWorld()->GetFirstPlayerController();
        auto Key = [PC](FKey Button, bool Down)
        {
            PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, Down ? IE_Pressed : IE_Released, Down ? 1.f : 0.f));
        };
        const FVector Here = Player->GetActorLocation();
        const float Yaw = Player->GetActorRotation().Yaw;
        if (ReviewFramesLeft == 0)
        {
            Player->ReviewCursor = FVector2D(.5, .5);
            Key(EKeys::D, true);
            Key(EKeys::W, true);
            ++ReviewFramesLeft;
        }
        if (ReviewFramesLeft == 1 && ReviewTimeSum > 1.f)
        {
            if (Here.Y < 2000. || FMath::Abs(Yaw) > .5f) return Fail(TEXT("slide key moved the aim or failed to slide"));
            if (FMath::Abs(Here.Z) > 60.) return Fail(TEXT("centred crosshair changed altitude"));
            Key(EKeys::D, false);
            Player->ReviewCursor = FVector2D(.5, .85);
            ++ReviewFramesLeft;
        }
        if (ReviewFramesLeft == 2 && ReviewTimeSum > 2.5f)
        {
            if (Here.Z > -1200.) return Fail(TEXT("chase flight ignored a lowered crosshair"));
            Player->ReviewCursor = FVector2D(.5, .08);
            ++ReviewFramesLeft;
        }
        static float Logged = 0.f;
        if (bFixturesOnly && ReviewTimeSum - Logged > .25f)
        {
            Logged = ReviewTimeSum;
            UE_LOG(LogTemp, Display, TEXT("Controls t=%.2f pos=%s yaw=%.1f nose=%.1f speed=%.0f"), ReviewTimeSum, *Here.ToCompactString(), Yaw, Player->GetNosePitch(), Player->Velocity.Size());
        }
        if (ReviewFramesLeft < 3 || ReviewTimeSum < 6.f) return;
        static float PadYaw = 0.f;
        if (ReviewFramesLeft == 3)
        {
            if (Here.Z < 600.) return Fail(TEXT("chase flight ignored a raised crosshair"));
            UE_LOG(LogTemp, Display, TEXT("FlightCheck slide keys and crosshair flight passed"));
            Key(EKeys::W, false);
            Player->ReviewCursor.Reset();
            PadYaw = Yaw;
            ++ReviewFramesLeft;
        }
        // The right stick turns the nose in chase view, then points it in tactical view.
        auto Axis = [PC](FKey Each, float Value) { PC->InputKey(FInputKeyEventArgs::CreateSimulated(Each, IE_Axis, Value, 1)); };
        if (ReviewFramesLeft == 4)
        {
            Axis(EKeys::Gamepad_RightX, 1.f);
            if (ReviewTimeSum < 7.f) return;
            if (!Gamepad::IsActive()) return Fail(TEXT("the gamepad was not noticed"));
            if (FMath::FindDeltaAngleDegrees(PadYaw, Yaw) < 40.f) return Fail(TEXT("the right stick did not turn the ship"));
            Player->SetCameraStyle(ECameraStyle::Tactical25D);
            ++ReviewFramesLeft;
        }
        if (ReviewFramesLeft == 5)
        {
            Axis(EKeys::Gamepad_RightX, -1.f);
            Axis(EKeys::Gamepad_LeftX, 1.f);
            Key(EKeys::Gamepad_LeftStick_Up, true);
            if (ReviewTimeSum < 9.f) return;
            const FVector Wanted = -Player->Camera->GetRightVector().GetSafeNormal2D();
            if (FVector::DotProduct(Player->GetActorForwardVector(), Wanted) < .98) return Fail(TEXT("the nose did not follow the stick in tactical view"));
            if (FVector::DotProduct(Player->Velocity, Player->GetActorRightVector()) < 800.) return Fail(TEXT("the left stick did not slide"));
            UE_LOG(LogTemp, Display, TEXT("FlightCheck gamepad flight passed"));
            Key(EKeys::Gamepad_LeftStick_Up, false);
            Gamepad::Release();
            Player->SetCameraStyle(ECameraStyle::ActionChase);
        }
        ReviewStage = 7;
        ReviewFramesLeft = 0;
        ReviewTimeSum = 0.f;
        // Five scattered interceptors against one capital, and a separate capital duel.
        auto Spawn = [this](const TCHAR* Ship, EShipFaction Side, const FVector& Where)
        {
            if (auto* Actor = SpawnFleetShip(Ship, Side, Where, FRotator(0, Side == EShipFaction::Katuri ? 0 : 180, 0), false))
            {
                Actor->CurrentHull = Actor->MaxHull = 1e6f;
                Actor->SetActorTickEnabled(true);
            }
        };
        Spawn(TEXT("nautilus"), EShipFaction::Katuri, FVector(0, 400000, 0));
        Spawn(TEXT("nautilus"), EShipFaction::Katuri, FVector(0, -400000, 0));
        Spawn(TEXT("bastion"), EShipFaction::Terran, FVector(72000, -400000, 0));
        for (int32 I = 0; I < 5; ++I)
            Spawn(TEXT("kestrel"), EShipFaction::Terran, FVector(62000 + I*6500, 400000 + (I % 2 ? 9000 : -9000), 0));
        // A duel for each pair of hostile sides, and two ships of one side that must leave each other alone.
        double Place = 900000;
        for (int32 A = 1; A < Factions::Count; ++A)
            for (int32 B = A + 1; B < Factions::Count; ++B, Place += 250000)
            {
                Spawn(TEXT("bastion"), Factions::All[A], FVector(0, Place, 0));
                Spawn(TEXT("bastion"), Factions::All[B], FVector(36000, Place, 0));
            }
        for (const double X : {0., 24000.}) Spawn(TEXT("lancer"), EShipFaction::Syrrith, FVector(X, 2400000, 0));
        return;
    }

    // Light craft must arrive as a group, and capitals must close and stay in the fight.
    if (ReviewStage == 7)
    {
        if (AlliedShips.Num() < 2 || HostileShips.Num() < 20) return Fail(TEXT("fleet tactics fixture lost ships"));
        static float Contact = 0.f;
        static int32 Most = 0, InRange = 0, Samples = 0;
        static float TopSpeed = 0.f, Tightest = 1.f;
        if (ReviewTimeSum <= Dt*1.5f) { Contact = TopSpeed = 0.f; Tightest = 1.f; Most = InRange = Samples = 0; }
        for (const auto& Ours : AlliedShips)
            for (const auto& Theirs : HostileShips)
                Tightest = FMath::Min(Tightest, float(FVector::Dist2D(Ours->GetActorLocation(), Theirs->GetActorLocation())/Ours->HoldDistance(Theirs.Get())));
        TopSpeed = FMath::Max(TopSpeed, float(AlliedShips[1]->GetVelocityVector().Size2D()/AlliedShips[1]->Spec.MaxSpeed));
        int32 Close = 0;
        for (int32 I = 1; I < 6; ++I)
            Close += FVector::Dist2D(HostileShips[I]->GetActorLocation(), AlliedShips[0]->GetActorLocation()) < HostileShips[I]->Spec.WeaponRange;
        if (Close && !Contact) Contact = ReviewTimeSum;
        if (Contact && ReviewTimeSum < Contact + 2.5f) Most = FMath::Max(Most, Close);
        const double Gap = FVector::Dist2D(AlliedShips[1]->GetActorLocation(), HostileShips[0]->GetActorLocation());
        if (ReviewTimeSum > 16.f) { ++Samples; InRange += Gap < AlliedShips[1]->Spec.WeaponRange; }
        static float Logged = 0.f;
        if (bFixturesOnly && FMath::Abs(ReviewTimeSum - Logged) > 1.f)
        {
            Logged = ReviewTimeSum;
            UE_LOG(LogTemp, Display, TEXT("Tactics t=%.0f close=%d forming=%d capital gap=%.0f speed=%.0f"), ReviewTimeSum, Close,
                HostileShips[1]->bWingForming, Gap, AlliedShips[1]->Velocity.Size2D());
        }
        if (ReviewTimeSum < 40.f) return;
        if (Most < 4) return Fail(*FString::Printf(TEXT("wing attacked piecemeal, %d of 5 together"), Most));
        if (InRange < Samples*.9f || HostileShips[0]->CurrentHull >= HostileShips[0]->MaxHull)
            return Fail(*FString::Printf(TEXT("capital drifted out of its fight, %d of %d samples in range"), InRange, Samples));
        for (int32 I = 6; I < 20; ++I)
            if ((HostileShips[I]->CurrentHull < HostileShips[I]->MaxHull) != (I < 18))
                return Fail(*FString::Printf(TEXT("side %d did not tell friend from foe"), int32(HostileShips[I]->Faction)));
        if (Tightest < .85f) return Fail(*FString::Printf(TEXT("ships crowded an enemy to %.0f%% of the standoff"), Tightest*100.f));
        if (TopSpeed < 1.6f) return Fail(*FString::Printf(TEXT("capital never pushed in (%.2f of its top speed)"), TopSpeed));
        UE_LOG(LogTemp, Display, TEXT("FlightCheck fleet tactics passed, %d of 5 attacked together, capital in range %d of %d, push at %.1f times its speed"), Most, InRange, Samples, TopSpeed);
        ClearAllShips();
        ReviewStage = 8;
        ReviewFramesLeft = 0;
        ReviewTimeSum = 0.f;
        Player->ResetFlightState(FTransform::Identity);
        // Five wingmen, an enemy next to them and the one the pilot wants dead far behind it.
        for (int32 I = 0; I < 5; ++I)
            if (auto* Mite = SpawnFleetShip(TEXT("mite"), EShipFaction::Katuri, FVector(-9000, (I-2)*2500, 0), FRotator::ZeroRotator, false))
            {
                Mite->CurrentHull = Mite->MaxHull = 1e6f;
                Mite->SetActorTickEnabled(true);
            }
        for (const FVector& Where : {FVector(14000, 0, 0), FVector(30000, 42000, 0)})
            if (auto* Foe = SpawnFleetShip(TEXT("corsair"), EShipFaction::Terran, Where, FRotator(0, 180, 0), false))
            {
                Foe->CurrentHull = Foe->MaxHull = 1e6f;
                Foe->SetActorTickEnabled(false);
            }
        return;
    }

    // Wings obey the pilot: everyone on the marked ship, then back into formation.
    if (ReviewStage == 8)
    {
        if (AlliedShips.Num() < 5 || HostileShips.Num() < 2) return Fail(TEXT("wing order fixture lost ships"));
        APlayerController* PC = GetWorld()->GetFirstPlayerController();
        auto Key = [PC](FKey Button, bool Down)
        {
            PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, Down ? IE_Pressed : IE_Released, Down ? 1.f : 0.f));
        };
        const auto* Command = GetWorld()->GetSubsystem<UFleetCommandSubsystem>();
        AAIShip* Marked = HostileShips.Last().Get();
        if (ReviewFramesLeft == 0 && ReviewTimeSum > 1.5f)
        {
            Player->LockedTarget = Marked;
            Key(EKeys::One, true);
            ++ReviewFramesLeft;
        }
        if (ReviewFramesLeft == 1 && ReviewTimeSum > 3.5f)
        {
            Key(EKeys::One, false);
            int32 Obeying = 0;
            for (const auto& Ship : AlliedShips) Obeying += Ship.IsValid() && Ship->GetCombatTarget() == Marked;
            if (Command->GetOrder() != EWingOrder::Attack || Obeying < 5)
                return Fail(*FString::Printf(TEXT("only %d of 5 wingmen attacked the marked ship"), Obeying));
            Key(EKeys::Three, true);
            ++ReviewFramesLeft;
        }
        if (ReviewFramesLeft == 2 && ReviewTimeSum > 14.f)
        {
            Key(EKeys::Three, false);
            double Farthest = 0.;
            for (const auto& Ship : AlliedShips)
                if (Ship.IsValid()) Farthest = FMath::Max(Farthest, FVector::Dist2D(Ship->GetActorLocation(), Player->GetActorLocation()));
            if (Farthest > 14000.) return Fail(*FString::Printf(TEXT("a wingman stayed %.0f cm away after the recall"), Farthest));
            Marked->CurrentHull = 1.f;
            Player->LockedTarget = Marked;
            Command->GetWorld()->GetSubsystem<UFleetCommandSubsystem>()->GiveOrder(EWingOrder::Attack);
            Marked->ForceExplode();
            ++ReviewFramesLeft;
        }
        if (ReviewFramesLeft < 3 || ReviewTimeSum < 15.5f) return;
        if (Command->GetOrder() != EWingOrder::Free) return Fail(TEXT("the attack order outlived its target"));
        UE_LOG(LogTemp, Display, TEXT("FlightCheck wing orders passed"));
        BeginRockCheck();
        return;
    }

    if (ReviewStage == 9)
    {
        FString Broken;
        const bool bDone = CheckRocks(Broken);
        if (!Broken.IsEmpty()) return Fail(*Broken);
        if (!bDone) return;
        ClearAllShips();
        if (bFixturesOnly) return BeginModes();
        ReviewStage = 2;
        ReviewFramesLeft = 0;
        UGameplayStatics::SetGamePaused(this, true);
        OpenMissionMenu();
        return;
    }

    // Drive the same key edges as a pilot while the simulation is paused.
    if (ReviewStage == 2)
    {
        APlayerController* PC = GetWorld()->GetFirstPlayerController();
        const int32 Frame = ReviewFramesLeft++;
        if (MissionSelection) UpdateMissionMenu(*PC);
        auto Tap = [PC](FKey Key)
        {
            PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f));
            PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f));
        };
        if (Frame == 0) Tap(EKeys::Down);
        if (Frame == 3)
        {
            if (MissionSelection != MissionMenu::Endless || CurrentMission != MissionMenu::Count || !UGameplayStatics::IsGamePaused(this))
                return Fail(TEXT("mission browsing advanced combat or did not wrap"));
            Tap(EKeys::M);
        }
        if (Frame == 6)
        {
            if (MissionSelection || CurrentMission != MissionMenu::Count || !UGameplayStatics::IsGamePaused(this))
                return Fail(TEXT("mission cancel did not restore pause"));
            OpenMissionMenu();
            Tap(EKeys::Up);
        }
        if (Frame == 9) Tap(EKeys::Enter);
        if (Frame == 12)
        {
            if (MissionSelection || CurrentMission != MissionMenu::Count - 1 || UGameplayStatics::IsGamePaused(this) ||
                Phase != EMissionPhase::IntroCutscene)
                return Fail(TEXT("mission launch failed"));
            for (const int32 Mission : {3, 8, 13, 18, 19, 21})
            {
                StartMission(Mission);
                StartInterlude();
                float Seconds = 0.f;
                for (; IsInterlude() && Seconds < 60.f; Seconds += .1f) UpdateInterlude(.1f);
                if (Seconds < 8.f || Seconds > 40.f || PhaseTime != 0.f || GetAliveAlliesCount() + GetAliveHostilesCount())
                    return Fail(TEXT("a scene did not hand over to its briefing"));
            }
            BeginModes();
        }
        return;
    }
    if (ReviewStage == 20)
    {
        bool bDone = false;
        if (const TCHAR* Broken = CheckModes(Dt, bDone)) return Fail(Broken);
        if (!bDone) return;
        UE_LOG(LogTemp, Display, TEXT("FlightCheck PASS"));
        FPlatformMisc::RequestExit(false);
        return;
    }

    // Stage 1: verify C1-C6, C9, C10 physics, interception, exclusions, boomerang reversal, guided rockets & powerups.
    if (ReviewStage == 1)
    {
        if (ReviewTimeSum < 1.25f) return;
        UE_LOG(LogTemp, Display, TEXT("FlightCheck round mask %d"), int32(RoundMask));
        if (ElevatedFactions != 3) return Fail(TEXT("missing formation depth on one or both sides"));
        if (!bSawTwinLaser) return Fail(TEXT("no hostile Twinboom laser fire"));
        if (RoundMask != 15) return Fail(TEXT("missing weapon type"));

        // C2: Overlapping player shots cross allied hull and both hit enemy.
        const AAIShip* Ally = AlliedShips.IsValidIndex(0) ? AlliedShips[0].Get() : nullptr;
        const AAIShip* ShieldGuard = AlliedShips.IsValidIndex(1) ? AlliedShips[1].Get() : nullptr;
        const AAIShip* Enemy = HostileShips.IsValidIndex(0) ? HostileShips[0].Get() : nullptr;
        if (!Ally || !ShieldGuard || !Enemy || Ally->CurrentShield != Ally->MaxShield ||
            !FMath::IsNearlyEqual(Enemy->CurrentShield, Enemy->MaxShield - 20.f))
            return Fail(TEXT("overlapping shots failed to cross friendly hull"));

        // C1: ShieldGuard sat directly behind two hostile rounds intercepted by player fire (head-on + oblique).
        if (ShieldGuard->CurrentShield != ShieldGuard->MaxShield)
            return Fail(TEXT("player round failed to intercept hostile fire in front of hull"));

        // C9/C10: Powerups collected by player (Beam +20 & DoubleFire 20s).
        if (Player->BeamAmmo < 20 || Player->DoubleFireTimer <= 10.f || Player->ActiveWeaponMode != EPilotWeaponMode::Beam)
            return Fail(TEXT("powerup pickup or weapon mode switch failed"));

        bool bBoomerangCurled = false;
        bool bDeadTargetReleased = false;
        bool bRocketCurved = false;
        bool bPulseStraight = false;
        bool bAllyPassedHostile = false;
        bool bHostilePassedAlly = false;
        bool bHostileEscapedIntercept = false;

        for (TActorIterator<AFighterProjectile> It(GetWorld()); It; ++It)
        {
            const FVector P = It->GetActorLocation();
            const FVector V = It->GetVelocity2D();
            if (It->GetRound() == EFlightRound::Seeker && FMath::Abs(P.Y - 40000.f) < 6000.f)
            {
                bBoomerangCurled = (V.X < -1500.f && P.Y > 40300.f && It->Tracks(AlliedShips[2].Get()));
            }
            if (It->GetRound() == EFlightRound::Seeker && FMath::Abs(P.Y - 90000.f) < 4000.f)
            {
                bDeadTargetReleased = (!It->Tracks(Enemy) && !It->Tracks(Ally) && V.X > 4000.f);
            }
            if (It->GetRound() == EFlightRound::Rocket && P.Y > 28000.f && P.Y < 39000.f)
            {
                bRocketCurved = (P.Y > 32200.f && V.Y > 2500.f);
            }
            if (It->GetRound() == EFlightRound::Pulse && FMath::Abs(P.Y - 20000.f) < 500.f)
            {
                bPulseStraight = (P.X > 9000.f && P.X < 11500.f && FMath::Abs(P.Y - 20000.f) < 1.f);
            }
            if (It->SourceFaction == EShipFaction::Terran && (FMath::Abs(P.Y - 60000.f) < 1500.f || FMath::Abs(P.Y - 70000.f) < 1500.f))
            {
                bHostileEscapedIntercept = true;
            }
            if (FMath::Abs(P.Y - 80000.f) < 500.f)
            {
                if (!It->IsPlayerOwned() && It->SourceFaction == EShipFaction::Katuri && P.X > 10000.f)
                    bAllyPassedHostile = true;
                if (It->SourceFaction == EShipFaction::Terran && P.X < 0.f)
                    bHostilePassedAlly = true;
            }
        }

        if (bHostileEscapedIntercept) return Fail(TEXT("hostile projectile survived player interception"));
        if (!bAllyPassedHostile || !bHostilePassedAlly) return Fail(TEXT("allied AI fire incorrectly collided with hostile fire"));
        if (!bBoomerangCurled) return Fail(TEXT("pink seeker did not perform boomerang reversal"));
        if (!bDeadTargetReleased) return Fail(TEXT("seeker failed to release destroyed target"));
        if (!bRocketCurved) return Fail(TEXT("guided rocket failed to curve toward off-axis target"));
        if (!bPulseStraight) return Fail(TEXT("straight pulse deviated or wrong speed"));

        FVector Impact;
        if (FlightCombat::SegmentsCross({-500,0,0}, {500,0,0}, {0,500,700}, {0,-500,700}, 200.f, Impact))
            return Fail(TEXT("rounds at different heights intercepted"));
        if (!FlightCombat::SegmentsCross({-500,0,0}, {500,0,1000}, {0,500,500}, {0,-500,500}, 200.f, Impact)
            || FMath::Abs(Impact.Z - 500) > .1f) return Fail(TEXT("3D intercept missed"));
        ReviewStage = 3;
        ReviewTimeSum = 0.f;
        ReviewFramesLeft = 0;
        return;
    }
    if (Phase == EMissionPhase::IntroCutscene)
    {
        if (!Player->IsInCutscene()) return Fail(TEXT("pilot has control during briefing"));
        for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
        {
            if (!It->bCutsceneShip && It->IsActorTickEnabled()) return Fail(TEXT("early combat"));
        }
        switch (CurrentMission)
        {
        case 1: UpdateM1Intro(Dt); break;
        case 2: UpdateM2Intro(Dt); break;
        case 3: UpdateM3Intro(Dt); break;
        case 4: UpdateM4Intro(Dt); break;
        case 5: UpdateM5Intro(Dt); break;
        case 6: UpdateM6Intro(Dt); break;
        case 7: UpdateM7Intro(Dt); break;
        case 8: UpdateM8Intro(Dt); break;
        case 9: UpdateM9Intro(Dt); break;
        case 10: UpdateM10Intro(Dt); break;
        case 11: UpdateM11Intro(Dt); break;
        case 12: UpdateM12Intro(Dt); break;
        default: UpdateLateIntro(Dt); break;
        }
        if (Phase == EMissionPhase::CombatWave1 && CurrentMission > MissionMenu::Count) return;
        if (Phase == EMissionPhase::CombatWave1)
        {
            const int32 ExpectedOpeners[] = {2, 2, 19, 2, 3, 3, 7, 7, 13, 15, 22, 26, 12, 17, 10, 7, 12, 19, 9, 18, 18};
            // M7 counts the first two supply ships separately from the defending wing.
            const int32 ExpectedNewAllies[] = {5, 5, 5, 4, 0, 7, 5, 8, 6, 8, 14, 16, 8, 7, 8, 8, 11, 12, 8, 13, 16};
            static_assert(UE_ARRAY_COUNT(ExpectedOpeners) == MissionMenu::Count);
            static_assert(UE_ARRAY_COUNT(ExpectedNewAllies) == MissionMenu::Count);
            // Late missions add Terran ships to match the returning fleet.
            const int32 Openers = GetAliveHostilesCount(), Planned = ExpectedOpeners[CurrentMission - 1];
            if ((CurrentMission >= 13 && ExpectedVeterans ? Openers < Planned : Openers != Planned) ||
                GetAliveAlliesCount() != InitialAllies + (CurrentMission == 7 ? 2 : 0) || Player->IsInCutscene())
                return Fail(TEXT("incorrect handoff"));
            if (InitialAllies + Reserve.Num() != ExpectedVeterans + ExpectedNewAllies[CurrentMission - 1] ||
                ReturningHulls.Num() != ExpectedVeterans)
                return Fail(TEXT("fleet not carried forward"));
            for (const auto& Entry : AlliedShips)
            {
                if (!Entry.IsValid() || Entry->bArriving || Entry->IsHidden() || !Entry->GetActorEnableCollision())
                    return Fail(TEXT("incomplete arrival"));
            }
            if (CurrentMission == 3)
            {
                // Nine ships regroup at the Outpost. The picket is nearest, but nobody starts within reach.
                int32 Regroupers = 0;
                for (const auto& Entry : HostileShips)
                {
                    if (Entry.IsValid() && Entry->Behavior == EAIBehavior::RegroupAtOutpost && Entry->PatrolWaypoints.Num() == 3)
                        Regroupers++;
                }
                if (Regroupers != 9) return Fail(TEXT("M3 missing 2 regrouping reinforcement squads"));
                for (const auto& Ally : AlliedShips)
                    for (const auto& Foe : HostileShips)
                        if (FVector::Dist2D(Ally->GetActorLocation(), Foe->GetActorLocation()) < Foe->Spec.WeaponRange)
                            return Fail(TEXT("M3 opens with ships already in weapon range"));
            }
            UE_LOG(LogTemp, Display, TEXT("FlightCheck M%d fleet=%d veterans=%d hostiles=%d"),
                CurrentMission, InitialAllies, ExpectedVeterans, GetAliveHostilesCount());
            UE_LOG(LogTemp, Display, TEXT("FlightCheck M%d handed over at %.1fs"), CurrentMission, ReviewTimeSum);
        }
        return;
    }
    if (CurrentMission >= 11)
    {
        // Cross the beam plane between strafing passes. Release both keys before
        // entering the collision fixtures or moving to the next mission.
        APlayerController* PC = GetWorld()->GetFirstPlayerController();
        const int32 Lift = IsCutsceneActive() ? 0 : FMath::Sin(ReviewTimeSum*2.f) > 0 ? 1 : -1;
        auto SetKey = [PC](FKey Key, bool Down)
        {
            if (PC->IsInputKeyDown(Key) != Down)
                PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key,Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f));
        };
        SetKey(EKeys::E, Lift > 0);
        SetKey(EKeys::Q, Lift < 0);
    }
    static float LowestHull = MAX_flt;
    if (ReviewTimeSum < 30.f) LowestHull = Player->MaxHull;
    LowestHull = FMath::Min(LowestHull, Player->CurrentHull);
    static double Pressure = 0.;
    static int32 PressureFrames = 0;
    if (OnlyMission)
    {
        Pressure += GetWorld()->GetSubsystem<UFleetCommandSubsystem>()->GetPilotPressure();
        ++PressureFrames;
    }
    // The simulation has no victory. Fly six waves, then lose and read back the score table.
    if (CurrentMission == MissionMenu::Endless)
    {
        if (Phase != EMissionPhase::Defeat && EndlessWave >= 7) NotifyPlayerDestroyed();
        if (Phase == EMissionPhase::Defeat)
        {
            if (EndlessWave < 5) return Fail(TEXT("the simulation ended too early"));
            EndlessRecord = nullptr;
            const UEndlessRecord* Record = GetEndlessRecord();
            if (Record->Runs.Num() != 1 || Record->Runs[0].Wave != EndlessWave || Record->Runs[0].Score != Score || !Score)
                return Fail(TEXT("the score table was not saved"));
            UE_LOG(LogTemp, Display, TEXT("FlightCheck endless reached wave %d at %.0fs, score %d, refits %d, lowest hull %.0f"),
                EndlessWave, ReviewTimeSum, Score, Player->Refits.Num(), LowestHull);
            UE_LOG(LogTemp, Display, TEXT("FlightCheck PASS"));
            FPlatformMisc::RequestExit(false);
            return;
        }
    }
    // The scripted pilot dies by chance now and then. Like a player, it may retry once in a campaign.
    static bool bRetried = false;
    if (Phase == EMissionPhase::Defeat && !OnlyMission && !bRetried)
    {
        bRetried = true;
        UE_LOG(LogTemp, Warning, TEXT("FlightCheck M%d lost at %.1fs, used the only retry"), CurrentMission, ReviewTimeSum);
        ReviewTimeSum = 0.f;
        StartMission(CurrentMission);
        return;
    }
    if (Phase == EMissionPhase::Defeat) return Fail(Player->CurrentHull <= 0 ? TEXT("pilot lost") : TEXT("objective lost"));
    if (Phase == EMissionPhase::Victory)
    {
        const bool bExpectEnemyFire = CurrentMission != 4; // Escorts can die before firing in the Atlas convoy.
        if ((bExpectEnemyFire && !bSawEnemyFire) || GetAliveHostilesCount() || (CurrentMission == 2 && !EscapedAllies))
            return Fail(TEXT("missing fire or premature victory"));
        UE_LOG(LogTemp, Display, TEXT("FlightCheck M%d won at %.1fs, hull=%.0f lowest=%.0f allies=%d jumped=%d kills=%d"),
            CurrentMission, ReviewTimeSum, Player->CurrentHull, LowestHull, GetAliveAlliesCount(), EscapedAllies, Kills);
        if (CurrentMission < MissionMenu::Count)
        {
            if (GetGrade(CurrentMission) != MissionGrade && !OnlyMission) return Fail(TEXT("grade not recorded"));
            if (RefitOffer.Num() != PilotRefits::Choices) return Fail(TEXT("victory offered no refits"));
            ChooseRefit(CurrentMission % PilotRefits::Choices);
            if (Refits.FindChecked(CurrentMission + 1).Num() != GetRefits().Num() + 1) return Fail(TEXT("a second choice added a second refit"));
        }
        // Count surviving non-stationary non-carrier-craft allies (stations and launched fighters do not bloat carry-over).
        int32 MobileSurvivors = 0;
        for (const auto& Ptr : AlliedShips)
        {
            if (const AAIShip* S = Ptr.Get(); S && !S->bDestroyed && !S->bEscaped && !S->IsStationary() && !S->bIsCarrierCraft)
                MobileSurvivors++;
        }
        ExpectedVeterans = CurrentMission == 2 ? EscapedAllies : MobileSurvivors + Reserve.Num();
        if (CurrentMission >= 13 && CurrentMission <= MissionMenu::Count)
        {
            // Replay the opening and lose it: the stranded ships, the timer, the station or the whole fleet.
            RestartMission();
            SkipIntro();
            if (!Goals.Num() || Reserve.Num() != FMath::Max(0, ReturningHulls.Num() - 8)) return Fail(TEXT("late mission retry lost its goals or reserve"));
            if (CurrentMission == 13)
            {
                const auto Stranded = ObjectiveStations;
                for (const auto& Ship : Stranded) if (Ship.IsValid()) Ship->ForceExplode();
            }
            else if (CurrentMission == 15) FindGoal("sovereign")->TimeLeft = Dt*.5f;
            else if (CurrentMission == 16) BossOutpost->ForceExplode();
            else if (CurrentMission == SafePassage) Meridian->ForceExplode();
            else if (CurrentMission == Garden) TransportsEscaped = 5;
            else
            {
                Reserve.Reset();
                const auto Line = AlliedShips;
                for (const auto& Ally : Line) if (Ally.IsValid()) Ally->ForceExplode();
            }
            UpdateCombat(Dt);
            if (Phase != EMissionPhase::Defeat) return Fail(TEXT("late mission could not be lost"));
            UE_LOG(LogTemp, Display, TEXT("FlightCheck M%d defeat works"), CurrentMission);
        }
        if (OnlyMission)
        {
            UE_LOG(LogTemp, Display, TEXT("FlightCheck mean pressure on the pilot %.1f"), Pressure/FMath::Max(1, PressureFrames));
            UE_LOG(LogTemp, Display, TEXT("FlightCheck PASS"));
            FPlatformMisc::RequestExit(false);
            return;
        }

        if (CurrentMission == 7 && (SuppliesDelivered < 6 || SuppliesDelivered + SuppliesLost != SuppliesTotal))
            return Fail(TEXT("incomplete resupply"));
        if (CurrentMission <= 3)
        {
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
        }

        if (CurrentMission < MissionMenu::Count)
        {
            ReviewTimeSum = 0.f;
            bSawEnemyFire = false;
            const TArray<FName> Expected = Checkpoints.FindChecked(CurrentMission + 1);
            const TArray<FName> Fitted = Refits.FindChecked(CurrentMission + 1);
            Checkpoints.Reset();
            Refits.Reset();
            StartMission(CurrentMission + 1);
            if (GetRefits() != Fitted || Player->Refits != Fitted) return Fail(TEXT("refits did not round-trip"));
            if (ReturningHulls != Expected) return Fail(TEXT("checkpoint did not round-trip"));
            return;
        }

        // Mid-climb input release must converge to the same height even away from the bounds.
        if (!FlightCombat::GetAutoReturnToPlane())
        {
            auto Coast = [](int32 Hz)
            {
                float Height = 0, Velocity = 0;
                for (int32 I=0; I<Hz/3; ++I) Height = FlightCombat::StepAltitude(Height,Velocity,1,1.f/Hz);
                const float Release = Height;
                for (int32 I=0; I<Hz; ++I) Height = FlightCombat::StepAltitude(Height,Velocity,0,1.f/Hz);
                return Height > Release && Velocity == 0 && FlightCombat::StepAltitude(Height,Velocity,0,1.f/Hz) == Height ? Height : -1.f;
            };
            const float At30 = Coast(30);
            if (At30 <= 0 || !FMath::IsNearlyEqual(At30,Coast(60),.1f)) return Fail(TEXT("vertical coast differs across tick rates"));
        }
        // C4: Direct unit checks on RS2 80% straight-shot intercept before Stage 1 flight fixture.
        {
            const FVector SideFull = FlightCombat::Intercept(FVector::ZeroVector, FVector(10000, 0, 0), FVector(0, 2000, 0), 8050.f);
            const FVector SideRS2 = FlightCombat::InterceptStraightRS2(FVector::ZeroVector, FVector(10000, 0, 0), FVector(0, 2000, 0), 8050.f);
            if (!FMath::IsNearlyEqual(SideRS2.Y, SideFull.Y * 0.8f, 5.f))
                return Fail(TEXT("C4 sideways 80% lead mismatch"));

            const FVector FastDepart = FlightCombat::InterceptStraightRS2(FVector::ZeroVector, FVector(5000, 0, 0), FVector(10000, 0, 0), 8050.f);
            if (FVector::Dist2D(FastDepart, FVector(5000, 0, 0)) > 1.f)
                return Fail(TEXT("C4 faster departing target did not fall back to direct aim"));

            const FVector PointBlank = FlightCombat::InterceptStraightRS2(FVector::ZeroVector, FVector(200, 0, 0), FVector(0, 2000, 0), 8050.f);
            if (FVector::Dist2D(PointBlank, FVector(200, 0, 0)) > 1.f)
                return Fail(TEXT("C4 point-blank shot did not fall back to direct aim"));
        }

        ReviewStage = 1;
        ReviewTimeSum = 0.f;
        ClearAllShips();
        Player->Refits = {TEXT("hull"), TEXT("hull")};
        Player->ApplyConfig();
        if (!FMath::IsNearlyEqual(Player->MaxHull, FSpaceGameConfig::Get().PlayerMaxHull * 1.3f)) return Fail(TEXT("refits do not stack"));
        Player->Refits.Reset(); // The fixtures expect the plain ship.
        // Hold the trigger into the amber zone and let go, then hold it far too long.
        Player->ResetWeaponLoadout();
        Player->ResetFlightState(FTransform(FVector(0, 500000, 0)));
        for (int32 I = 0; I < 30; ++I) Player->FirePrimary();
        Player->UpdateHeat(.5f);
        if (Player->Heat > 0.f || Player->ChargedShots <= 0) return Fail(TEXT("a timed release did not vent the gun"));
        for (int32 I = 0; I < 60; ++I) Player->FirePrimary();
        if (!Player->bOverheated || Player->NextShotDelay() <= Player->FireCooldown) return Fail(TEXT("the gun did not overheat"));
        Player->UpdateHeat(.5f);
        if (Player->ChargedShots) return Fail(TEXT("an overheated gun was charged"));
        Player->UpdateHeat(5.f);
        if (Player->bOverheated) return Fail(TEXT("the gun did not cool down"));
        for (TActorIterator<AFighterProjectile> It(GetWorld()); It; ++It) It->Destroy();
        {
            TMap<int32, FString>& Grades = LoadRecord()->Grades;
            Grades.Reset();
            CyclePilotHull();
            if (GetPilotHull() != 0) return Fail(TEXT("a locked ship was available"));
            for (int32 I = 1; I <= 3; ++I) Grades.Add(I, TEXT("A"));
            CyclePilotHull();
            if (PilotHulls::All[GetPilotHull()].Key != FString(TEXT("mite"))) return Fail(TEXT("three good grades did not unlock the Mite"));
            UCampaignRecord* Fresh = NewObject<UCampaignRecord>(this);
            Fresh->Grades = Grades;
            Fresh->Hull = LoadRecord()->Hull;
            Fresh->Missions = MissionMenu::Count;
            CampaignRecord = Fresh;
            LoadRecord()->Destroyed = {{TEXT("haven"), 24}, {TEXT("dart"), 3}};
            Career::FBattle Fought;
            if (!Career::Finish(*LoadRecord(), Fought).IsEmpty()) return Fail(TEXT("a medal came too early"));
            ++LoadRecord()->Destroyed.FindOrAdd(TEXT("haven"));
            if (Career::Finish(*LoadRecord(), Fought).Num() != 1 || Career::Finish(*LoadRecord(), Fought).Num())
                return Fail(TEXT("25 capital kills did not earn exactly one medal"));
            SaveRecord();
            CampaignRecord = nullptr;
            if (LoadRecord()->Medals.Num() != 1 || Career::Kills(*LoadRecord()) != 28) return Fail(TEXT("the career was not saved"));
            if (GetPilotHull() != 1) return Fail(TEXT("the chosen ship was not saved"));
            LoadRecord()->Hull = TEXT("vesper");
            Player->PilotHull = 0;
        }

        // Place player cleanly at a safe fixture position and spawn two RS2 powerups right on top to verify pickup collection.
        Player->ResetFlightState(FTransform(FRotator::ZeroRotator, FVector(-20000, 0, 0)));
        Player->SetCutsceneControl(false);
        Player->BeamAmmo = 0;
        Player->ActiveWeaponMode = EPilotWeaponMode::Pulse;
        ASpacePowerup::SpawnPowerup(GetWorld(), FVector(-20000, 0, 0), EPowerupType::BeamWeapon, FVector::ZeroVector);
        ASpacePowerup::SpawnPowerup(GetWorld(), FVector(-20000, 0, 0), EPowerupType::DoubleFire, FVector::ZeroVector);

        const FVector Origin(0.f, 50000.f, 0.f);
        AAIShip* Ally = SpawnFleetShip(TEXT("nautilus"), EShipFaction::Katuri, Origin + FVector(6500, 0, 0), FRotator::ZeroRotator, false);
        AAIShip* ShieldGuard = SpawnFleetShip(TEXT("kestrel"), EShipFaction::Katuri, FVector(500, 60000, 0), FRotator::ZeroRotator, false);
        AAIShip* BoomerangTarget = SpawnFleetShip(TEXT("kestrel"), EShipFaction::Katuri, FVector(-8500, 44500, 0), FRotator::ZeroRotator, false);
        AAIShip* Enemy = SpawnFleetShip(TEXT("bastion"), EShipFaction::Terran, Origin + FVector(15000, 0, 0), FRotator::ZeroRotator, false);
        AAIShip* RocketTarget = SpawnFleetShip(TEXT("bastion"), EShipFaction::Terran, FVector(12000, 38000, 0), FRotator::ZeroRotator, false);
        AAIShip* Doomed = SpawnFleetShip(TEXT("dart"), EShipFaction::Terran, FVector(6000, 96000, 0), FRotator::ZeroRotator, false);

        if (!Ally || !ShieldGuard || !BoomerangTarget || !Enemy || !RocketTarget || !Doomed)
            return Fail(TEXT("could not spawn test targets"));
        for (AAIShip* S : {Ally, ShieldGuard, BoomerangTarget, Enemy, RocketTarget, Doomed})
            S->SetActorTickEnabled(false);

        auto SpawnTestRound = [&](AActor* OwnerActor, EShipFaction Faction, const FVector& Loc, const FVector& Vel,
                                  EFlightRound Round, AActor* Target, float Dmg = 10.f) -> AFighterProjectile*
        {
            AFighterProjectile* Bolt = GetWorld()->SpawnActor<AFighterProjectile>(Loc, Vel.Rotation());
            if (!Bolt) return nullptr;
            Bolt->InitProjectile(OwnerActor, Vel, FLinearColor::White, Faction, Dmg);
            Bolt->ConfigureRound(Round, Target);
            return Bolt;
        };

        SpawnTestRound(Enemy, EShipFaction::Terran, FVector(0, 40000, 0), FVector(6900, 0, 0), EFlightRound::Seeker, BoomerangTarget);
        SpawnTestRound(Ally, EShipFaction::Katuri, FVector(0, 90000, 0), FVector(6900, 0, 0), EFlightRound::Seeker, Doomed);
        Doomed->ForceExplode();
        SpawnTestRound(Ally, EShipFaction::Katuri, FVector(0, 30000, 0), FVector(8050, 0, 0), EFlightRound::Rocket, RocketTarget);
        SpawnTestRound(Enemy, EShipFaction::Terran, FVector(0, 20000, 0), FVector(8050, 0, 0), EFlightRound::Pulse, nullptr);

        for (int32 I = 0; I < 2; ++I)
        {
            if (!SpawnTestRound(Player, EShipFaction::Katuri, Origin, FVector(24000, 0, 0), EFlightRound::Plasma, nullptr, 10.f))
                return Fail(TEXT("could not spawn overlapping player bolt"));
        }

        // C1 Head-on & oblique 90-degree interceptions:
        SpawnTestRound(Enemy, EShipFaction::Terran, FVector(6500, 60000, 0), FVector(-8050, 0, 0), EFlightRound::Pulse, nullptr, 40.f);
        SpawnTestRound(Player, EShipFaction::Katuri, FVector(2000, 60000, 0), FVector(24000, 0, 0), EFlightRound::Plasma, nullptr, 26.f);

        SpawnTestRound(Enemy, EShipFaction::Terran, FVector(8012.5f, 70000, 0), FVector(-8050, 0, 0), EFlightRound::Seeker, nullptr, 40.f);
        SpawnTestRound(Player, EShipFaction::Katuri, FVector(6000, 64000, 0), FVector(0, 24000, 0), EFlightRound::Plasma, nullptr, 26.f);

        // C2 Exclusion: Allied AI round passes through hostile round without intercepting.
        SpawnTestRound(Ally, EShipFaction::Katuri, FVector(0, 80000, 0), FVector(11500, 0, 0), EFlightRound::Plasma, nullptr, 10.f);
        SpawnTestRound(Enemy, EShipFaction::Terran, FVector(7000, 80000, 0), FVector(-8050, 0, 0), EFlightRound::Pulse, nullptr, 10.f);
        return;
    }

    UpdateCombat(Dt);
    if (IsCutsceneActive()) return;
    for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
    {
        if (It->bDestroyed || It->bEscaped || It->bArriving || It->bCutsceneShip) continue;
        const double Height = FMath::Abs(It->GetActorLocation().Z);
        if (Height > (It->IsStationary() ? .1 : FlightCombat::GetFormationAltitude() + .1))
            return Fail(TEXT("ship outside formation altitude bounds"));
        if (Height > 200.) ElevatedFactions |= It->Faction == EShipFaction::Katuri ? 1 : 2;
    }
    for (TActorIterator<AFighterProjectile> It(GetWorld()); It; ++It)
    {
        if (Factions::IsFoe(It->SourceFaction))
        {
            bSawEnemyFire = true;
            if (It->GetStyle() == EShotStyle::TwinLaser) bSawTwinLaser = true;
            RoundMask |= 1 << static_cast<uint8>(It->GetRound());
        }
        if (It->GetActorLocation().ContainsNaN()) return Fail(TEXT("invalid shot trajectory"));
    }

    // In Mission 4, prioritize whichever Atlas transport is closest to escaping through the Jump Point.
    AAIShip* Target = nullptr;
    if (CurrentMission == 4)
    {
        float BestDist = TNumericLimits<float>::Max();
        for (const auto& Ptr : HostileShips)
        {
            if (AAIShip* H = Ptr.Get(); H && H->bIsTransport && !H->bDestroyed && !H->bEscaped && !H->bArriving)
            {
                const float D = FVector::Dist2D(H->GetActorLocation(), JumpPointLocation);
                if (D < BestDist) { BestDist = D; Target = H; }
            }
        }
    }
    // Prefer nearby hangars without bypassing the fighter screen.
    if (CurrentMission >= 8)
    {
        float Best = TNumericLimits<float>::Max();
        for (const auto& Ref : HostileShips)
        {
            AAIShip* Ship = Ref.Get();
            if (!Ship || Ship->bDestroyed || Ship->bEscaped || Ship->bArriving) continue;
            const float Range = FVector::Dist2D(Ship->GetActorLocation(),Player->GetActorLocation());
            const float Priority = Range < 18500.f ? .45f : Ship->bIsCarrier ? .72f :
                Ship->IsStationary() ? .84f : Ship->bIsCarrierCraft ? 1.08f : 1.f;
            // Shielded ships can wait. Tugs on their way to a station cannot.
            const float Urgency = Ship->IncomingDamageMultiplier < .4f ? 3.f : CurrentMission >= 13 && Ship->bIsTransport ? .5f : 1.f;
            const float Cost = (Range+9000.f)*Priority*Urgency*(Ship == Player->GetLockedTarget() ? .90f : 1.f);
            if (Cost < Best) { Target = Ship; Best = Cost; }
        }
        Player->LockedTarget = Target;
    }
    if (!Target)
    {
        Player->LockedTarget.Reset();
        Player->EnsureValidTarget();
        Target = Player->GetLockedTarget();
    }
    // Visit Voss's ships once their attackers are gone or far off.
    if (FVector Link; GetLinkPoint(Player->GetActorLocation(), Link) &&
        (!Target || FVector::Dist2D(Target->GetActorLocation(), Link) > 20000.))
    {
        const FVector To = (Link - Player->GetActorLocation())*FVector(1,1,0);
        Player->SetActorRotation(FMath::RInterpConstantTo(Player->GetActorRotation(), FRotator(0, To.Rotation().Yaw, 0), Dt, Player->YawRateDeg));
        if (To.Size() > 8000.) Player->Velocity += To.GetSafeNormal() * (Player->ThrustAcceleration * Dt);
        return;
    }
    if (!Target) return;
    // Sit inside the nearest open warp ring once nothing is left to shoot around it.
    const FWarpBeacon* Ring = nullptr;
    for (const FWarpBeacon& Beacon : Beacons)
        if (!Beacon.bOurs && (!Ring || FVector::Dist2D(Beacon.Where, Player->GetActorLocation()) < FVector::Dist2D(Ring->Where, Player->GetActorLocation()))) Ring = &Beacon;
    if (Ring && FVector::Dist2D(Target->GetActorLocation(), Ring->Where) > 24000.)
    {
        const FVector To = (Ring->Where - Player->GetActorLocation())*FVector(1,1,0);
        Player->SetActorRotation(FMath::RInterpConstantTo(Player->GetActorRotation(), FRotator(0, To.Rotation().Yaw, 0), Dt, Player->YawRateDeg));
        if (To.Size() > 5000.) Player->Velocity += To.GetSafeNormal() * (Player->ThrustAcceleration * Dt);
        return;
    }
    const FVector Lead = Player->ComputeLeadPoint(Target);
    const FVector Delta = Lead - Player->GetActorLocation();
    Player->bHasMouseAim = true;
    Player->WorldAimPoint = Lead;
    Player->SetActorRotation(FMath::RInterpConstantTo(Player->GetActorRotation(), FRotator(0, Delta.Rotation().Yaw, 0), Dt, Player->YawRateDeg));
    const float Dist2D = Delta.Size2D();
    // Mission 3 is wide enough that the pilot reaches the outpost before the fleet does.
    const bool bStandOff = CurrentMission >= 6 || CurrentMission == 3;
    // Orbit outside capital hulls in the late battles, widening standoff when
    // shields dip so heavy Bastion/Lancer/Twinboom crossfire does not focus down the pilot.
    if (bStandOff)
    {
        const bool bLowShield = Player->CurrentShield < Player->MaxShield * 0.45f;
        const float BaseStandoff = Target->IsStationary() ? 33000.f : (CurrentMission >= 11 ? 30500.f : 23000.f);
        const float Standoff = bLowShield ? (BaseStandoff + 11000.f) : BaseStandoff;
        const float Closing = FMath::Clamp((Dist2D - Standoff) / 4500.f, -.85f, 1.f);
        Player->Velocity += Player->GetActorForwardVector() * (Closing * Player->ThrustAcceleration * Dt);
        if (Dist2D < Standoff + 6000.f)
            Player->Velocity += Player->GetActorRightVector() * (Player->StrafeAcceleration * Dt);
    }
    else if (Dist2D > 12500.f)
        Player->Velocity += Player->GetActorForwardVector() * (Player->ThrustAcceleration * Dt);
    else if (Dist2D < 8500.f)
        Player->Velocity += (Player->GetActorRightVector() * 0.7f - Player->GetActorForwardVector() * 0.6f) * (Player->StrafeAcceleration * Dt);
    if (Dist2D > (bStandOff ? 42000.f : 20500.f)) return;
    static bool bVenting = false;
    bVenting = Player->UsesHeat() && (Player->Heat > .85f || (bVenting && Player->Heat > 0.f));
    if (Player->FireTimer <= 0.f && !bVenting)
    {
        Player->FirePrimary();
        Player->FireTimer = Player->NextShotDelay();
    }
    if (Player->SalvoTimer <= 0.f)
    {
        Player->FireSalvo();
        Player->SalvoTimer = Player->SalvoCooldown;
    }
}
#endif
