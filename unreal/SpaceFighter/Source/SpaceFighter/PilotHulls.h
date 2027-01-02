#pragma once

#include "CoreMinimal.h"

// The ships the pilot can fly in missions. Factors apply to the [Player] values.
namespace PilotHulls
{
    struct FHull
    {
        const TCHAR* Key;
        const TCHAR* Name;
        const TCHAR* Summary;
        int32 Unlock;  // Missions won with grade A or S.
        float Speed, Turn, Hull, Shield;
        float Damage;  // Of all guns together, however many the hull has.
        float Rate, SalvoRate;
    };

    inline constexpr FHull All[] = {
        {TEXT("vesper"), TEXT("VESPER"), TEXT("Balanced fighter"), 0, 1.f, 1.f, 1.f, 1.f, 1.f, 1.f, 1.f},
        {TEXT("mite"), TEXT("MITE"), TEXT("Fast and fragile"), 3, 1.18f, 1.25f, .65f, .8f, .9f, 1.15f, 1.25f},
        {TEXT("talon"), TEXT("TALON"), TEXT("Slow, tough, hits hard"), 6, .84f, .78f, 1.6f, 1.3f, 1.35f, .9f, 1.f},
    };
    inline constexpr int32 Count = UE_ARRAY_COUNT(All);

    int32 IndexOf(FName Key); // The Vesper for anything unknown.
}
