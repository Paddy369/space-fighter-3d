#pragma once

#include "CoreMinimal.h"

class UCampaignRecord;

// The pilot's lifetime numbers and medals. Both are saved in UCampaignRecord.
namespace Career
{
    // What a finished battle adds to the record.
    struct FBattle
    {
        int32 Mission = 0, Difficulty = 0, Chain = 0, Wave = 0;
        float Seconds = 0.f;
        bool bVictory = false, bShipLost = false, bFullHull = false, bAllGoals = false, bBonus = false;
    };

    struct FMedal
    {
        const TCHAR* Key;
        const TCHAR* Name;
        const TCHAR* Text;
        int32 Tier;   // 0 bronze, 1 silver, 2 gold.
        int32 Points; // Of its star.
        bool (*Earned)(const UCampaignRecord& Record, const FBattle& Battle);
    };

    extern const FMedal Medals[];
    extern const int32 MedalCount;
    inline constexpr int32 Columns = 5;

    int32 Kills(const UCampaignRecord& Record);
    TArray<int32> Finish(UCampaignRecord& Record, const FBattle& Battle); // The medals just won.
}
