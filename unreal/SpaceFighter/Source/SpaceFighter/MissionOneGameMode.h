#pragma once

#include "CoreMinimal.h"
#include "SpaceFighterGameMode.h"
#include "MissionOneGameMode.generated.h"

UCLASS()
class SPACEFIGHTER_API AMissionOneGameMode : public ASpaceFighterGameMode
{
	GENERATED_BODY()

public:
	AMissionOneGameMode();

	virtual void ResetArena() override;
};
