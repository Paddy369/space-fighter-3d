#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "SpaceFighterGameMode.generated.h"

UCLASS()
class SPACEFIGHTER_API ASpaceFighterGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ASpaceFighterGameMode();

	UFUNCTION(BlueprintCallable, Category = "Arena")
	virtual void ResetArena();

	virtual void RestartPlayer(AController* NewPlayer) override;

protected:
	virtual void BeginPlay() override;
};
