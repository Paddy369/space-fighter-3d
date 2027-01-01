#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "SpaceFighterHUD.generated.h"

UCLASS()
class SPACEFIGHTER_API ASpaceFighterHUD : public AHUD
{
    GENERATED_BODY()

public:
    virtual void DrawHUD() override;

private:
    UPROPERTY(Transient)
    TObjectPtr<UFont> BodyFont;

    UPROPERTY(Transient)
    TObjectPtr<UFont> TitleFont;

    TWeakObjectPtr<class AAIShip> PreviousTarget;
    float DisplayedShield = 0.f, DisplayedHull = 0.f;
    float TargetShield = 0.f, TargetHull = 0.f;
    FString LastWaveTitle;
    float BannerTime = 0.f;
};
