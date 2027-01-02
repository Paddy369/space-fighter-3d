#pragma once

#include "CoreMinimal.h"

// Improvements to the pilot's ship, one chosen after each victory. They stack.
namespace PilotRefits
{
    struct FRefit
    {
        const TCHAR* Key;
        const TCHAR* Name;
        const TCHAR* Effect;
        float Step; // Gain per level.
    };

    inline constexpr int32 MaxLevel = 3;
    inline constexpr int32 Choices = 3;
    inline constexpr FRefit All[] = {
        {TEXT("hull"), TEXT("CHITIN PLATING"), TEXT("+15% hull"), .15f},
        {TEXT("shield"), TEXT("DEEP CELLS"), TEXT("+20% shield"), .20f},
        {TEXT("recharge"), TEXT("QUICK CAPACITORS"), TEXT("Shield recharges 25% sooner and faster"), .25f},
        {TEXT("damage"), TEXT("FOCUSED COILS"), TEXT("+10% gun damage"), .10f},
        {TEXT("rate"), TEXT("TWIN FEEDS"), TEXT("+8% rate of fire"), .08f},
        {TEXT("salvo"), TEXT("SALVO LOADER"), TEXT("Salvo is ready 20% faster"), .20f},
        {TEXT("drive"), TEXT("TUNED DRIVES"), TEXT("+6% speed and thrust"), .06f},
        {TEXT("boost"), TEXT("BOOST RESERVE"), TEXT("Boost lasts 25% longer"), .25f},
    };

    int32 Level(const TArray<FName>& Owned, FName Key);
    // 1 without the refit, more with each level.
    float Scale(const TArray<FName>& Owned, const TCHAR* Key);
    // The same mission and refits always bring the same offer, so a replay cannot reroll it.
    TArray<int32> Offer(int32 Mission, const TArray<FName>& Owned);
}
