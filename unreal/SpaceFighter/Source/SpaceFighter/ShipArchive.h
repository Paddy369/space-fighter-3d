#pragma once

#include "CoreMinimal.h"

class UStaticMesh;

// The page of the mission chooser that turns every ship of the five fleets.
namespace ShipArchive
{
    struct FEntry
    {
        const TCHAR* Key;
        const TCHAR* Class;
        const TCHAR* Weapon; // What AAIShip::FireAt fires from its mounts.
        const TCHAR* Story;
    };
    inline constexpr int32 ShipCount = 59;
    inline constexpr int32 FirstShip[] = {0, 13, 28, 38, 48, ShipCount}; // Of each faction, in the order of EShipFaction.
    inline int32 SideOf(int32 Index) { int32 Side = 0; while (Index >= FirstShip[Side+1]) ++Side; return Side; }
    const FEntry& Get(int32 Index);

    // Relative to the centre of the HUD safe area, like the rest of the chooser.
    inline FBox2D Side(int32 Index)
    {
        const float Left = -740.f + (Index % 3)*101.f, Top = -336.f + (Index/3)*36.f;
        return FBox2D({Left,Top}, {Left+98,Top+32});
    }
    // Only the ships of the chosen faction are listed.
    inline FBox2D Row(int32 Index)
    {
        const float Top = -228.f + (Index - FirstShip[SideOf(Index)])*39.f;
        return FBox2D({-740,Top}, {-440,Top+35});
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
