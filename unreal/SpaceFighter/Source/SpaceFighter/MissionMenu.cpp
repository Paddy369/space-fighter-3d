#include "MissionMenu.h"

#include "BattleAudio.h"
#include "SafeSave.h"
#include "FighterPawn.h"
#include "FleetCheckpoint.h"
#include "GameFramework/PlayerController.h"
#include "GameMenu.h"
#include "Gamepad.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "MissionOneDirector.h"

void AMissionOneDirector::OpenMissionMenu()
{
    bReturnToPause = UGameplayStatics::IsGamePaused(this);
    UGameplayStatics::SetGamePaused(this, true);
    MissionSelection = CurrentMission;
    GetEndlessRecord();
    LoadBattle();
    bBattleSetup = false;
    MenuPage = MissionMenu::EPage::Map;
    LoadRecord();
    SavedMissions.Reset();
    SavedRosterLabels.Reset();
    auto FormatRoster = [](const TArray<FName>& Hulls) -> FString
    {
        if (Hulls.Num() == 0) return TEXT("Local forces only");
        TMap<FName, int32> Counts;
        for (const FName Key : Hulls) Counts.FindOrAdd(Key)++;
        TArray<FString> Parts;
        for (const auto& Pair : Counts)
        {
            const FShipSpec* Spec = FShipCatalog::Find(Pair.Key);
            FString Label = Spec ? Spec->DisplayName : Pair.Key.ToString();
            Label.RemoveFromStart(TEXT("Katuri "));
            Label.RemoveFromStart(TEXT("Terran "));
            Parts.Add(FString::Printf(TEXT("%dx %s"), Pair.Value, *Label));
            if (Parts.Num() >= 4) break;
        }
        return FString::Join(Parts, TEXT(" · "));
    };
    for (int32 I = 2; I <= MissionMenu::Count; ++I)
    {
        const TArray<FName>* Found = Checkpoints.Find(I);
        TArray<FName> Loaded;
        if (!Found)
        {
            const FString Slot = FleetSlotPrefix + FString::FromInt(I);
            if (SafeSave::Exists(Slot))
            {
                if (UFleetCheckpoint* Save = Cast<UFleetCheckpoint>(SafeSave::Read(Slot)))
                {
                    Loaded = Save->Hulls;
                    Found = &Loaded;
                }
            }
        }
        if (Found)
        {
            SavedMissions.Add(I);
            SavedRosterLabels.Add(I, FormatRoster(*Found));
            if (bOpeningMenu) MissionSelection = I;
        }
    }
}

FString AMissionOneDirector::GetMissionRosterSummary(int32 Number) const
{
    if (const FString* Summary = SavedRosterLabels.Find(Number))
    {
        return *Summary;
    }
    return Number > MissionMenu::Count ? TEXT("Simulated ships") : TEXT("Local forces only");
}

void AMissionOneDirector::CloseMissionMenu(bool bLaunch)
{
    ShowMenuPage(MissionMenu::EPage::Map);
    bLaunched = bLaunch;
    const int32 Selection = MissionSelection;
    MissionSelection = 0;
    bBattleSetup = false;
    bOpeningMenu = false;
    UGameplayStatics::SetGamePaused(this, !bLaunch && bReturnToPause);
    if (USpaceMenuSubsystem* Menu = USpaceMenuSubsystem::Get(GetWorld()))
    {
        Menu->SuppressToggleThisFrame();
    }
    if (bLaunch)
    {
        Score = Kills = PlayerKills = 0;
        bHasAmmoSnapshot = false;
        if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
        {
            Player->ResetWeaponLoadout();
        }
        StartMission(Selection);
        if (!bSelfReviewMode) StartInterlude();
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
    if (!Gamepad::IsActive() && Scale > 0 && PC.GetMousePosition(X,Y))
        MenuCursor = FVector2D(X - Width*.5f, Y - Height*.5f) / Scale;

    auto Pressed = [&PC](FKey Key) { return Gamepad::Pressed(PC, Key); };
    USpaceMenuSubsystem* Menu = USpaceMenuSubsystem::Get(GetWorld());
    const bool bMissionKey = Menu ? Menu->WasActionPressed(PC, EFlightAction::MissionMenu) : Pressed(EKeys::M);
    const bool Click = Pressed(EKeys::LeftMouseButton);
    constexpr int32 Pages = int32(EPage::Count);
    int32 Page = int32(MenuPage) + int32(Pressed(EKeys::Tab) || PC.WasInputKeyJustPressed(EKeys::Gamepad_RightShoulder)) -
        int32(PC.WasInputKeyJustPressed(EKeys::Gamepad_LeftShoulder));
    for (int32 I = 0; Click && I < Pages; ++I) if (Tab(I).IsInside(MenuCursor)) Page = I;
    if (Page != int32(MenuPage))
    {
        bBattleSetup = false;
        ShowMenuPage(EPage((Page + Pages) % Pages));
        UBattleAudio::PlayLocal(GetWorld(), TEXT("UITick"), .34f);
        return;
    }
    if (MenuPage == EPage::Ships && !bMissionKey && UpdateArchive(PC)) return;
    if (MissionSelection == Custom && !bMissionKey && UpdateBattleSetup(PC)) return;
    bBattleSetup = false;
    if (Menu)
    {
        const bool bOnDifficulty = Click && Difficulty.IsInside(MenuCursor);
        const bool bLowerHalf = MenuCursor.X < Difficulty.GetCenter().X;
        if (Pressed(EKeys::Left) || (bOnDifficulty && bLowerHalf)) Menu->CycleDifficulty(-1);
        if (Pressed(EKeys::Right) || (bOnDifficulty && !bLowerHalf)) Menu->CycleDifficulty(1);
    }
    if (Pressed(EKeys::H) || PC.WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Top) || (Click && Hull.IsInside(MenuCursor)))
    {
        CyclePilotHull();
        return;
    }
    if (bOpeningMenu)
    {
        if (Click && OpenOptions.IsInside(MenuCursor))
        {
            ShowMenuPage(EPage::Map);
            MissionSelection = 0;
            if (Menu) Menu->OpenPauseMenu(EPauseMenuTab::Options);
            return;
        }
        if (Click && OpenQuit.IsInside(MenuCursor))
        {
            UKismetSystemLibrary::QuitGame(GetWorld(), &PC, EQuitPreference::Quit, false);
            return;
        }
    }
    if (bMissionKey || Pressed(EKeys::Escape) || Pressed(EKeys::RightMouseButton) ||
        (!bOpeningMenu && Click && Back.IsInside(MenuCursor)))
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
        MissionSelection = MissionSelection % Total + 1;
    if (Pressed(EKeys::Up) || Pressed(EKeys::PageUp) || Pressed(EKeys::MouseScrollUp))
        MissionSelection = (MissionSelection + Total - 2) % Total + 1;
    if (Click)
    {
        const double Now = FPlatformTime::Seconds();
        for (int32 I = 1; I <= Total; ++I)
        {
            if (Row(I).IsInside(MenuCursor) || (I <= Count && FVector2D::Distance(Node(I), MenuCursor) < NodeRadius))
            {
                if (MissionSelection == I && LastMenuClickMission == I && (Now - LastMenuClickTime) < 0.42)
                {
                    if (I == Custom) bBattleSetup = true;
                    else CloseMissionMenu(true);
                    return;
                }
                MissionSelection = I;
                LastMenuClickMission = I;
                LastMenuClickTime = Now;
                break;
            }
        }
    }
}
