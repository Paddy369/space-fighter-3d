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
};
