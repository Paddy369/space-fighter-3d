#include "SpaceFighterHUD.h"

#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "TargetShip.h"

void ASpaceFighterHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas || !GEngine)
	{
		return;
	}

	UFont* Font = GEngine->GetMediumFont();
	const AFighterPawn* Pawn = Cast<AFighterPawn>(GetOwningPawn());
	const FLinearColor Cyan(0.50f, 0.87f, 0.94f, 1.f);
	const FLinearColor White(0.92f, 0.95f, 1.0f, 1.f);
	const FLinearColor Muted(0.62f, 0.72f, 0.84f, 1.f);
	const FLinearColor Orange(0.99f, 0.58f, 0.44f, 1.f);
	const FLinearColor Red(0.95f, 0.28f, 0.28f, 1.f);

	if (Pawn)
	{
		const FString ModeLabel = Pawn->GetFlightMode() == EFlightMode::Overhead2D
			? TEXT("OVERHEAD 2.5D")
			: TEXT("FREE 3D CHASE");
		DrawText(FString::Printf(TEXT("SHIP: %s"), *Pawn->GetCurrentShipName()), Cyan, 28.f, 24.f, Font, 1.15f);
		DrawText(FString::Printf(TEXT("MODE: %s   |   SPEED: %.0f m/s"), *ModeLabel, Pawn->GetCurrentSpeedMs()),
		         White, 28.f, 52.f, Font, 1.0f);
		DrawText(FString::Printf(TEXT("SOCKETS: %d drive / %d weapon"),
		                         Pawn->GetEngineSocketCount(), Pawn->GetWeaponSocketCount()),
		         Muted, 28.f, 78.f, Font, 0.9f);
		DrawText(TEXT("W/S Thrust/Brake  A/D Turn  Up/Down Pitch(3D)  Q/E Roll(3D)  Space Fire  C Mode  [ ] Ship  R Reset"),
		         Muted, 28.f, Canvas->SizeY - 38.f, Font, 0.88f);
	}

	ATargetShip* Nearest = nullptr;
	float BestDistSq = TNumericLimits<float>::Max();
	const FVector RefLoc = Pawn ? Pawn->GetActorLocation() : FVector::ZeroVector;
	for (TActorIterator<ATargetShip> It(GetWorld()); It; ++It)
	{
		const float DistSq = FVector::DistSquared(RefLoc, It->GetActorLocation());
		if (DistSq < BestDistSq)
		{
			BestDistSq = DistSq;
			Nearest = *It;
		}
	}

	if (Nearest)
	{
		const float RightX = Canvas->SizeX - 310.f;
		const float DistM = FMath::Sqrt(BestDistSq) * 0.01f;
		DrawText(FString::Printf(TEXT("TARGET: %s (%.0f m)"), *Nearest->DisplayName, DistM),
		         Orange, RightX, 24.f, Font, 1.05f);
		if (Nearest->bDestroyed)
		{
			DrawText(TEXT("TARGET DESTROYED - Press R to Respawn"), Red, RightX, 54.f, Font, 0.95f);
		}
		else
		{
			const float Pct = Nearest->MaxHealth > 0.f ? FMath::Clamp(Nearest->CurrentHealth / Nearest->MaxHealth, 0.f, 1.f) : 0.f;
			DrawRect(FLinearColor(0.08f, 0.12f, 0.18f, 0.85f), RightX, 54.f, 260.f, 18.f);
			DrawRect(Orange, RightX + 2.f, 56.f, 256.f * Pct, 14.f);
			DrawText(FString::Printf(TEXT("HP: %.0f / %.0f"), Nearest->CurrentHealth, Nearest->MaxHealth),
			         White, RightX, 78.f, Font, 0.9f);
		}
	}

	// Minimal centre reticle / heading pip.
	const float CX = Canvas->SizeX * 0.5f;
	const float CY = Canvas->SizeY * 0.5f;
	DrawLine(CX - 12.f, CY, CX - 4.f, CY, Cyan, 1.5f);
	DrawLine(CX + 4.f, CY, CX + 12.f, CY, Cyan, 1.5f);
	DrawLine(CX, CY - 12.f, CX, CY - 4.f, Cyan, 1.5f);
	DrawLine(CX, CY + 4.f, CX, CY + 12.f, Cyan, 1.5f);
}
