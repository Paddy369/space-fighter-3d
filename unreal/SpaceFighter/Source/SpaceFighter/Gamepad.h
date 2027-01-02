#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"

class APlayerController;
enum class EFlightAction : uint8;

// A fixed twin-stick layout beside the rebindable keys. The left stick thrusts and slides,
// the right stick aims. See AFighterPawn::ReadPadAim for the aim assist.
namespace Gamepad
{
    // True from the first gamepad input until a key or the mouse is used again.
    bool IsActive();
    void Track(const APlayerController& PC);
    void Release(); // Hand control back to the mouse and keys.

    FKey ForAction(EFlightAction Action);
    FString Label(EFlightAction Action);
    // A menu key or the button that stands in for it.
    bool Pressed(const APlayerController& PC, const FKey& Key);
    // -1 to 1 with a round dead zone and finer control near the middle. Up is positive.
    FVector2D Stick(const APlayerController& PC, bool bRight);
    void Rumble(APlayerController* PC, float Strength, float Seconds);
}
