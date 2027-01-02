#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "CustomBattle.generated.h"

// A battle put together by the player: where, with what fleet and against what.
namespace CustomBattle
{
    enum class ERow : uint8 { Sector, Fleet, Enemy, Force, Mix, Waves, Rook, Difficulty, Count };
    inline constexpr int32 Rows = int32(ERow::Count);

    // Relative to the centre of the HUD safe area, like the rest of the chooser.
    inline FBox2D RowBox(int32 Index)
    {
        const float Top = 112.f + Index*34.f;
        return FBox2D({-276,Top}, {384,Top+31});
    }
    inline constexpr float ValueLeft = -40.f; // The left half of the value steps down, the right half up.

    const TCHAR* RowName(int32 Index);
    const TCHAR* RowHelp(int32 Index, int32 Value);
    FString ValueText(int32 Index, int32 Value);
}

UCLASS()
class UCustomBattleSetup : public USaveGame
{
    GENERATED_BODY()

public:
    UPROPERTY()
    TArray<int32> Values = {0, 2, 0, 1, 0, 2, 0}; // One for each ERow before the difficulty.

    int32 Get(CustomBattle::ERow Row) const { return Values.IsValidIndex(int32(Row)) ? Values[int32(Row)] : 0; }
    void Step(CustomBattle::ERow Row, int32 By);
    void Repair(); // Puts a damaged or older save back into range.
};
