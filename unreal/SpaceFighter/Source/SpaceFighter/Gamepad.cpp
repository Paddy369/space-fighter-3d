#include "Gamepad.h"

#include "GameFramework/PlayerController.h"
#include "GameMenu.h"

namespace Gamepad
{
    static bool bActive = false;
    static FVector2D LastMouse = FVector2D::ZeroVector;

    struct FButton { EFlightAction Action; FKey Key; const TCHAR* Label; };
    static const TArray<FButton>& Buttons()
    {
        static const TArray<FButton> Table = {
            {EFlightAction::Thrust, EKeys::Gamepad_LeftStick_Up, TEXT("L-STICK")},
            {EFlightAction::Brake, EKeys::Gamepad_LeftStick_Down, TEXT("L-STICK")},
            {EFlightAction::TurnLeft, FKey(), TEXT("L-STICK")}, // Read as an axis.
            {EFlightAction::TurnRight, FKey(), TEXT("L-STICK")},
            {EFlightAction::Climb, EKeys::Gamepad_RightShoulder, TEXT("RB")},
            {EFlightAction::Dive, EKeys::Gamepad_LeftShoulder, TEXT("LB")},
            {EFlightAction::Boost, EKeys::Gamepad_LeftTrigger, TEXT("LT")},
            {EFlightAction::FirePrimary, EKeys::Gamepad_RightTrigger, TEXT("RT")},
            {EFlightAction::FireSalvo, EKeys::Gamepad_FaceButton_Bottom, TEXT("A")},
            {EFlightAction::Flip, EKeys::Gamepad_FaceButton_Right, TEXT("B")},
            {EFlightAction::TargetLock, EKeys::Gamepad_FaceButton_Left, TEXT("X")},
            {EFlightAction::CycleWeaponNext, EKeys::Gamepad_FaceButton_Top, TEXT("Y")},
            {EFlightAction::ToggleCamera, EKeys::Gamepad_RightThumbstick, TEXT("R3")},
            {EFlightAction::MissionMenu, EKeys::Gamepad_Special_Left, TEXT("VIEW")},
        };
        return Table;
    }

    bool IsActive() { return bActive; }
    void Release() { bActive = false; }

    void Track(const APlayerController& PC)
    {
        static TArray<FKey> Pads, Others;
        if (!Pads.Num())
        {
            TArray<FKey> All;
            EKeys::GetAllKeys(All);
            for (const FKey& Key : All)
                if (Key.IsDigital() && !Key.IsTouch() && !Key.IsGesture()) (Key.IsGamepadKey() ? Pads : Others).Add(Key);
        }
        FVector2D Mouse = LastMouse;
        float X, Y;
        if (PC.GetMousePosition(X, Y)) Mouse = FVector2D(X, Y);
        const bool bMoved = FVector2D::DistSquared(Mouse, LastMouse) > 16.;
        LastMouse = Mouse;
        auto Down = [&PC](const FKey& Key) { return PC.IsInputKeyDown(Key); };
        if (bActive) bActive = !bMoved && !Others.ContainsByPredicate(Down);
        else bActive = Pads.ContainsByPredicate(Down) || !Stick(PC, false).IsNearlyZero(.2) || !Stick(PC, true).IsNearlyZero(.2);
    }

    FKey ForAction(EFlightAction Action)
    {
        const FButton* Found = Buttons().FindByPredicate([Action](const FButton& Each) { return Each.Action == Action; });
        return Found ? Found->Key : FKey();
    }

    FString Label(EFlightAction Action)
    {
        const FButton* Found = Buttons().FindByPredicate([Action](const FButton& Each) { return Each.Action == Action; });
        return Found ? Found->Label : TEXT("—");
    }

    bool Pressed(const APlayerController& PC, const FKey& Key)
    {
        struct FTwin { FKey Key, Button, Stick; };
        static const TArray<FTwin> Twins = {
            {EKeys::Up, EKeys::Gamepad_DPad_Up, EKeys::Gamepad_LeftStick_Up},
            {EKeys::Down, EKeys::Gamepad_DPad_Down, EKeys::Gamepad_LeftStick_Down},
            {EKeys::Left, EKeys::Gamepad_DPad_Left, EKeys::Gamepad_LeftStick_Left},
            {EKeys::Right, EKeys::Gamepad_DPad_Right, EKeys::Gamepad_LeftStick_Right},
            {EKeys::Enter, EKeys::Gamepad_FaceButton_Bottom, FKey()},
            {EKeys::Escape, EKeys::Gamepad_FaceButton_Right, EKeys::Gamepad_Special_Right},
            {EKeys::R, EKeys::Gamepad_FaceButton_Left, FKey()},
        };
        if (PC.WasInputKeyJustPressed(Key)) return true;
        const FTwin* Twin = Twins.FindByPredicate([&Key](const FTwin& Each) { return Each.Key == Key; });
        return Twin && (PC.WasInputKeyJustPressed(Twin->Button) || (Twin->Stick.IsValid() && PC.WasInputKeyJustPressed(Twin->Stick)));
    }

    FVector2D Stick(const APlayerController& PC, bool bRight)
    {
        const FVector2D Raw(PC.GetInputAnalogKeyState(bRight ? EKeys::Gamepad_RightX : EKeys::Gamepad_LeftX),
                            PC.GetInputAnalogKeyState(bRight ? EKeys::Gamepad_RightY : EKeys::Gamepad_LeftY));
        constexpr double Dead = .16;
        const double Size = FMath::Min(1., Raw.Size());
        if (Size <= Dead) return FVector2D::ZeroVector;
        return Raw.GetSafeNormal() * FMath::Pow((Size - Dead) / (1. - Dead), 1.5);
    }

    void Rumble(APlayerController* PC, float Strength, float Seconds)
    {
        if (bActive && PC && Strength > .05f)
            PC->PlayDynamicForceFeedback(FMath::Min(1.f, Strength), Seconds, true, true, true, true);
    }
}
