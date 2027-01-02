#pragma once

#include "CoreMinimal.h"

class UStaticMesh;

// The page of the mission chooser that turns every ship of both fleets.
namespace ShipArchive
{
    struct FEntry
    {
        const TCHAR* Key;
        const TCHAR* Class;
        const TCHAR* Weapon; // What AAIShip::FireAt fires from its mounts.
        const TCHAR* Story;
    };
    inline constexpr int32 Count = 28, Katuri = 13; // The Katuri ships come first.
    const FEntry& Get(int32 Index);

    // Relative to the centre of the HUD safe area, like the rest of the chooser.
    inline FBox2D Row(int32 Index)
    {
        const float Top = -316.f + Index*24.f + (Index >= Katuri ? 24.f : 0.f);
        return FBox2D({-740,Top}, {-440,Top+22});
    }
    inline const FBox2D Window({-420,-338}, {390,380});

    struct FState
    {
        int32 Index = 0;
        int32 Shown = INDEX_NONE;
        float Yaw = 0.f, Pitch = -20.f;
        float Distance = 0.f;
        float PixelsPerMetre = 0.f; // In HUD units, at the distance of the ship.
        float Length = 0.f;         // Metres.
        int32 Mounts = 0;
        FVector2D Drag = FVector2D::ZeroVector;
        // The view to return to.
        TWeakObjectPtr<AActor> View;
        FTransform Camera;
        float FieldOfView = 62.f;
    };
}
