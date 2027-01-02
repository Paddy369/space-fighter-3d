#include "PilotRefits.h"

#include "BattleAudio.h"
#include "FighterPawn.h"
#include "FlightDisplay.h"
#include "Gamepad.h"
#include "GameFramework/PlayerController.h"
#include "MissionMenu.h"
#include "MissionOneDirector.h"

namespace PilotRefits
{
    int32 Level(const TArray<FName>& Owned, FName Key)
    {
        int32 Count = 0;
        for (const FName Each : Owned) Count += Each == Key;
        return FMath::Min(Count, MaxLevel);
    }

    float Scale(const TArray<FName>& Owned, const TCHAR* Key)
    {
        for (const FRefit& Refit : All)
            if (FCString::Strcmp(Refit.Key, Key) == 0) return 1.f + Refit.Step * Level(Owned, Key);
        return 1.f;
    }

    TArray<int32> Offer(int32 Mission, const TArray<FName>& Owned)
    {
        TArray<int32> Pool;
        for (int32 I = 0; I < UE_ARRAY_COUNT(All); ++I) if (Level(Owned, All[I].Key) < MaxLevel) Pool.Add(I);
        FRandomStream Dice(Mission * 7919 + Owned.Num() * 31);
        for (int32 I = Pool.Num() - 1; I > 0; --I) Pool.Swap(I, Dice.RandRange(0, I));
        Pool.SetNum(FMath::Min(Choices, Pool.Num()));
        return Pool;
    }
}

void AMissionOneDirector::ChooseRefit(int32 Index)
{
    if (!RefitOffer.IsValidIndex(Index)) return;
    RefitChoice = Index;
    TArray<FName> Owned = Refits.FindRef(CurrentMission);
    Owned.Add(PilotRefits::All[RefitOffer[Index]].Key);
    Refits.Add(CurrentMission + 1, MoveTemp(Owned));
    WriteCheckpoint(CurrentMission + 1);
}

void AMissionOneDirector::UpdateRefitChoice(const APlayerController& PC)
{
    static const FKey Keys[] = {EKeys::One, EKeys::Two, EKeys::Three};
    int32 Pick = INDEX_NONE;
    for (int32 I = 0; I < UE_ARRAY_COUNT(Keys); ++I) if (PC.WasInputKeyJustPressed(Keys[I])) Pick = I;
    const int32 Count = RefitOffer.Num();
    if (Count && Gamepad::Pressed(PC, EKeys::Left)) Pick = (RefitChoice + Count - 1) % Count;
    if (Count && Gamepad::Pressed(PC, EKeys::Right)) Pick = (RefitChoice + 1) % Count;
    if (!RefitOffer.IsValidIndex(Pick) || Pick == RefitChoice) return;
    ChooseRefit(Pick);
    UBattleAudio::PlayLocal(GetWorld(), TEXT("UIConfirm"), .4f);
}

namespace FlightDisplay
{
    void DrawRefits(FDisplay& D, const AMissionOneDirector& M, float Bottom)
    {
        const TArray<int32>& Offer = M.GetRefitOffer();
        if (!Offer.Num()) return;
        constexpr float Width = 372.f, Height = 104.f, Gap = 16.f;
        const TArray<FName> Owned = M.GetRefits();
        const float Top = Bottom - Height - 20.f;
        float X = D.W*.5f - (Offer.Num()*(Width + Gap) - Gap)*.5f;
        D.Title(TEXT("REFIT YOUR SHIP"), X, Top - 21, 20, Ice);
        D.Label(Gamepad::IsActive() ? TEXT("D-PAD   CHOOSE") : TEXT("1 - 3   CHOOSE"), X + Offer.Num()*(Width + Gap) - Gap, Top - 21, 16, Muted, EAlign::Right);
        for (int32 I = 0; I < Offer.Num(); ++I, X += Width + Gap)
        {
            const PilotRefits::FRefit& Refit = PilotRefits::All[Offer[I]];
            const bool Active = I == M.GetRefitChoice();
            const FLinearColor Hue = Active ? Mint : Muted;
            D.Box(X, Top, Width, Height, Alpha(Ink, .9f));
            D.Fade(X, Top, Width, Height, Alpha(Hue, Active ? .26f : .08f), Alpha(Hue, .03f));
            D.Box(X, Top, Active ? 4 : 2, Height, Hue);
            D.Title(FString::FromInt(I + 1), X + 28, Top + 30, 26, Hue, EAlign::Center);
            D.Title(Refit.Name, X + 52, Top + 30, 20, Active ? Ice : Muted, EAlign::Left, Width - 130);
            D.Label(Refit.Effect, X + 52, Top + 68, 18, Active ? Ice : Muted, EAlign::Left, Width - 66);
            const int32 Level = PilotRefits::Level(Owned, Refit.Key);
            for (int32 Pip = 0; Pip < PilotRefits::MaxLevel; ++Pip)
                D.Box(X + Width - 66 + Pip*18, Top + 25, 13, 9,
                      Pip < Level ? Mint : Pip == Level && Active ? Alpha(Mint, .5f) : Alpha(Muted, .25f));
        }
    }
}
