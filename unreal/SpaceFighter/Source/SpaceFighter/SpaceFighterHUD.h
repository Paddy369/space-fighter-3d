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

    FString LastWaveTitle;
    float BannerTime = 0.f;
};
