// The part of the headless flight check that covers flight school.
#include "MissionOneDirector.h"

#if WITH_EDITOR
#include "AIShip.h"
#include "FighterPawn.h"
#include "FleetCheckpoint.h"
#include "GameConfig.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "MissionMenu.h"

// Flies every lesson with real key presses. Returns what went wrong, if anything.
const TCHAR* AMissionOneDirector::CheckModes(float Dt, bool& bDone)
{
    using FlightSchool::EStep;
    AFighterPawn* Player = CastChecked<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    APlayerController* PC = GetWorld()->GetFirstPlayerController();
    auto Press = [PC](FKey Key, bool bDown)
    {
        if (PC->IsInputKeyDown(Key) != bDown)
            PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
    };
    auto Tap = [PC](FKey Key)
    {
        PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f));
        PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f));
    };
    auto Next = [this]
    {
        ++ReviewFramesLeft;
        ReviewTimeSum = 0.f;
    };
    static EStep Last = EStep::Count;
    static int32 Beat = 0;
    static bool bLeft = false, bLost = false;
    if (MissionSelection) UpdateMissionMenu(*PC);

    switch (ReviewFramesLeft)
    {
    case 0:
        if (!MissionSelection) OpenMissionMenu();
        MissionSelection = MissionMenu::School;
        Tap(EKeys::Enter);
        Next();
        break;
    case 1:
        if (ReviewTimeSum < .2f) break;
        if (MissionSelection || CurrentMission != MissionMenu::School || UGameplayStatics::IsGamePaused(this)) return TEXT("flight school did not start");
        SkipIntro();
        Next();
        break;
    case 2:
    {
        if (MissionSelection) break; // Looking at the list in the middle of a lesson.
        if (Phase == EMissionPhase::Victory)
        {
            for (const FKey& Key : {EKeys::W, EKeys::S, EKeys::A, EKeys::D, EKeys::E, EKeys::Q, EKeys::LeftShift, EKeys::SpaceBar, EKeys::RightMouseButton}) Press(Key, false);
            CampaignRecord = nullptr;
            if (!bLeft || !bLost || !LoadRecord()->bSchool || LoadRecord()->Grades.Contains(CurrentMission)) return TEXT("flight school was not recorded as passed");
            UE_LOG(LogTemp, Display, TEXT("FlightCheck flight school passed in %.0fs"), MissionElapsedSec);
            bDone = true;
            return nullptr;
        }
        if (Phase == EMissionPhase::Defeat || ReviewTimeSum > 30.f)
        {
            UE_LOG(LogTemp, Error, TEXT("Lesson %d, %.2f and %.2f done"), int32(School.Step) + 1, School.Parts[0], School.Parts[1]);
            return TEXT("a lesson could not be finished");
        }
        if (Last != School.Step)
        {
            Last = School.Step;
            ReviewTimeSum = 0.f;
            Beat = 0;
        }
        ++Beat;
        const bool bPulse = Beat % 20 == 10; // Taps need a pause between them.
        if (Last == EStep::Boost && !bLeft)
        {
            bLeft = true;
            OpenMissionMenu();
            Tap(EKeys::Escape);
            break;
        }
        if (Last == EStep::Fight && !bLost)
        {
            bLost = true;
            UGameplayStatics::ApplyDamage(Player, 1e6f, nullptr, this, nullptr);
        }
        const bool bFly = Last == EStep::Throttle && School.Parts[0] < 1.f;
        Press(EKeys::W, bFly);
        Press(EKeys::S, Last == EStep::Throttle && !bFly);
        Press(EKeys::A, Last == EStep::Slide && School.Parts[0] < 1.f);
        Press(EKeys::D, Last == EStep::Slide && School.Parts[0] >= 1.f);
        Press(EKeys::E, Last == EStep::Altitude && School.Parts[0] < 1.f);
        Press(EKeys::Q, Last == EStep::Altitude && School.Parts[0] >= 1.f);
        Press(EKeys::LeftShift, Last == EStep::Boost);
        Press(EKeys::RightMouseButton, Last == EStep::Salvo);
        Press(EKeys::SpaceBar, Last == EStep::Gunnery || Last == EStep::Weapons || Last == EStep::Fight ||
              (Last == EStep::Heat && !Player->bOverheated && Player->Heat < FSpaceGameConfig::Get().PlayerHeatVent + .05f && School.Parts[0] < 1.f));
        if (bPulse && Last == EStep::Loop) Tap(EKeys::X);
        if (bPulse && Last == EStep::Targets) Tap(EKeys::Tab);
        if (bPulse && Last == EStep::Weapons && School.Parts[0] < 1.f) Tap(EKeys::F);
        if (bPulse && Last == EStep::Orders && ReviewTimeSum > 3.f) Tap(School.Parts[0] < 1.f ? EKeys::One : EKeys::Two);
        if (bPulse && Last == EStep::Camera) Tap(EKeys::C);
        if (Last == EStep::Gunnery || Last == EStep::Fight)
            if (const AAIShip* Prey = Player->GetLockedTarget())
            {
                Player->CurrentHull = Player->MaxHull;
                Player->SetActorRotation(FRotator(0, (Player->ComputeLeadPoint(Prey) - Player->GetActorLocation()).Rotation().Yaw, 0));
                if (Last == EStep::Fight && ReviewTimeSum > 12.f)
                    for (const auto& Foe : TArray(HostileShips)) if (Foe.IsValid() && !Foe->bArriving) Foe->ForceExplode();
            }
        UpdateCombat(Dt);
        break;
    }
    default: break;
    }
    if (ReviewTimeSum > 60.f) return TEXT("the modes check stalled");
    return nullptr;
}
#endif
