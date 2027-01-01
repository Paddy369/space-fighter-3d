#include "MissionMenu.h"

#include "GameFramework/PlayerController.h"
#include "GameMenu.h"
#include "Kismet/GameplayStatics.h"
#include "MissionOneDirector.h"

void AMissionOneDirector::OpenMissionMenu()
{
    bReturnToPause = UGameplayStatics::IsGamePaused(this);
    UGameplayStatics::SetGamePaused(this, true);
    MissionSelection = CurrentMission;
    SavedMissions.Reset();
    for (int32 I = 2; I <= MissionMenu::Count; ++I)
    {
        if (Checkpoints.Contains(I) || UGameplayStatics::DoesSaveGameExist(FleetSlotPrefix + FString::FromInt(I), 0))
        {
            SavedMissions.Add(I);
            if (bOpeningMenu) MissionSelection = I;
        }
    }
}

void AMissionOneDirector::CloseMissionMenu(bool bLaunch)
{
    const int32 Selection = MissionSelection;
    MissionSelection = 0;
    bOpeningMenu = false;
    UGameplayStatics::SetGamePaused(this, !bLaunch && bReturnToPause);
    if (USpaceMenuSubsystem* Menu = USpaceMenuSubsystem::Get(GetWorld()))
    {
        Menu->SuppressToggleThisFrame();
    }
    if (bLaunch)
    {
        Score = Kills = 0;
        StartMission(Selection);
    }
}

void AMissionOneDirector::UpdateMissionMenu(APlayerController& PC)
{
    using namespace MissionMenu;
    int32 Width, Height;
    PC.GetViewportSize(Width, Height);
    const float Scale = FMath::Min(Width / 1600.f, Height / 900.f);
    float X, Y;
    MenuCursor = FVector2D(-2000,-2000);
    if (Scale > 0 && PC.GetMousePosition(X,Y))
        MenuCursor = FVector2D(X - Width*.5f, Y - Height*.5f) / Scale;

    auto Pressed = [&PC](FKey Key) { return PC.WasInputKeyJustPressed(Key); };
    USpaceMenuSubsystem* Menu = USpaceMenuSubsystem::Get(GetWorld());
    const bool bMissionKey = Menu ? Menu->WasActionPressed(PC, EFlightAction::MissionMenu) : Pressed(EKeys::M);
    const bool Click = Pressed(EKeys::LeftMouseButton);
    if (bMissionKey || Pressed(EKeys::Escape) || Pressed(EKeys::RightMouseButton) ||
        (Click && Back.IsInside(MenuCursor)))
    {
        if (!bOpeningMenu) CloseMissionMenu(false);
        return;
    }
    if (Pressed(EKeys::Enter) || (Click && Launch.IsInside(MenuCursor)))
    {
        CloseMissionMenu(true);
        return;
    }

    if (Pressed(EKeys::Down) || Pressed(EKeys::PageDown) || Pressed(EKeys::MouseScrollDown))
        MissionSelection = MissionSelection % Count + 1;
    if (Pressed(EKeys::Up) || Pressed(EKeys::PageUp) || Pressed(EKeys::MouseScrollUp))
        MissionSelection = (MissionSelection + Count - 2) % Count + 1;
    if (Click)
    {
        for (int32 I = 1; I <= Count; ++I)
            if (Row(I).IsInside(MenuCursor)) MissionSelection = I;
    }
}
