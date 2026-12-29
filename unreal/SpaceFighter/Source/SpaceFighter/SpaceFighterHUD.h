#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "SpaceFighterHUD.generated.h"

class AFighterPawn;
class AMissionOneDirector;

UCLASS()
class SPACEFIGHTER_API ASpaceFighterHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

private:
	void DrawShadowedText(const FString& Text, const FLinearColor& Color, float X, float Y, UFont* Font, float Scale = 1.f);
	void DrawCenteredText(const FString& Text, const FLinearColor& Color, float CenterX, float Y, UFont* Font, float Scale = 1.f);
	void DrawDiamond(float X, float Y, float Radius, const FLinearColor& Color, float Thickness = 1.6f);
	void DrawTriangle(float X, float Y, float Radius, const FLinearColor& Color, float Thickness = 1.6f);
	void DrawRing(float X, float Y, float Radius, int32 Segments, const FLinearColor& Color, float Thickness = 1.5f);
	void DrawCornerFrame(float X, float Y, float W, float H, const FLinearColor& Color, float CornerLen = 12.f, float Thickness = 2.0f);
	void DrawRightText(const FString& Text, const FLinearColor& Color, float RightX, float Y, UFont* Font, float Scale = 1.f);
	void DrawCutsceneOverlay(const AMissionOneDirector* Director, UFont* Font, float W, float H);
	void DrawCombatIndicators(AFighterPawn* Pawn, APlayerController* PC, UFont* Font, float W, float H);
	void DrawRadar(const AFighterPawn* Pawn, const AMissionOneDirector* Director, UFont* Font, float W, float H);
	void DrawStatusBars(const AFighterPawn* Pawn, UFont* Font, float W, float H);
	void DrawMissionPanel(const AMissionOneDirector* Director, UFont* Font, float W);

	float LetterboxAlpha = 0.f;
	float LastWaveBannerTime = 0.f;
	FString LastWaveTitle;
};
