#include "SpaceFighterHUD.h"

#include "AIShip.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "FighterProjectile.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "MissionOneDirector.h"
#include "SpacePowerup.h"
#include "TargetShip.h"

void ASpaceFighterHUD::DrawShadowedText(const FString& Text, const FLinearColor& Color, float X, float Y, UFont* Font, float Scale)
{
	DrawText(Text, FLinearColor(0.f, 0.f, 0.f, Color.A * 0.85f), X + 1.5f, Y + 1.5f, Font, Scale);
	DrawText(Text, Color, X, Y, Font, Scale);
}

void ASpaceFighterHUD::DrawCenteredText(const FString& Text, const FLinearColor& Color, float CenterX, float Y, UFont* Font, float Scale)
{
	float TW = 0.f, TH = 0.f;
	GetTextSize(Text, TW, TH, Font, Scale);
	DrawShadowedText(Text, Color, CenterX - TW * 0.5f, Y, Font, Scale);
}

void ASpaceFighterHUD::DrawRightText(const FString& Text, const FLinearColor& Color, float RightX, float Y, UFont* Font, float Scale)
{
	float TW = 0.f, TH = 0.f;
	GetTextSize(Text, TW, TH, Font, Scale);
	DrawShadowedText(Text, Color, RightX - TW, Y, Font, Scale);
}

void ASpaceFighterHUD::DrawDiamond(float X, float Y, float Radius, const FLinearColor& Color, float Thickness)
{
	DrawLine(X, Y - Radius, X + Radius, Y, Color, Thickness);
	DrawLine(X + Radius, Y, X, Y + Radius, Color, Thickness);
	DrawLine(X, Y + Radius, X - Radius, Y, Color, Thickness);
	DrawLine(X - Radius, Y, X, Y - Radius, Color, Thickness);
}

void ASpaceFighterHUD::DrawTriangle(float X, float Y, float Radius, const FLinearColor& Color, float Thickness)
{
	DrawLine(X, Y - Radius, X + Radius * 0.9f, Y + Radius * 0.8f, Color, Thickness);
	DrawLine(X + Radius * 0.9f, Y + Radius * 0.8f, X - Radius * 0.9f, Y + Radius * 0.8f, Color, Thickness);
	DrawLine(X - Radius * 0.9f, Y + Radius * 0.8f, X, Y - Radius, Color, Thickness);
}

void ASpaceFighterHUD::DrawCornerFrame(float X, float Y, float W, float H, const FLinearColor& Color, float CornerLen, float Thickness)
{
	const FLinearColor Subtle(Color.R, Color.G, Color.B, Color.A * 0.30f);
	DrawLine(X, Y, X + W, Y, Subtle, 1.f);
	DrawLine(X, Y + H, X + W, Y + H, Subtle, 1.f);
	DrawLine(X, Y, X, Y + H, Subtle, 1.f);
	DrawLine(X + W, Y, X + W, Y + H, Subtle, 1.f);

	DrawLine(X, Y, X + CornerLen, Y, Color, Thickness);
	DrawLine(X, Y, X, Y + CornerLen, Color, Thickness);
	DrawLine(X + W - CornerLen, Y, X + W, Y, Color, Thickness);
	DrawLine(X + W, Y, X + W, Y + CornerLen, Color, Thickness);
	DrawLine(X, Y + H, X + CornerLen, Y + H, Color, Thickness);
	DrawLine(X, Y + H - CornerLen, X, Y + H, Color, Thickness);
	DrawLine(X + W - CornerLen, Y + H, X + W, Y + H, Color, Thickness);
	DrawLine(X + W, Y + H - CornerLen, X + W, Y + H, Color, Thickness);
}

void ASpaceFighterHUD::DrawRing(float X, float Y, float Radius, int32 Segments, const FLinearColor& Color, float Thickness)
{
	const float Step = (2.f * PI) / Segments;
	for (int32 i = 0; i < Segments; ++i)
	{
		const float A0 = i * Step;
		const float A1 = (i + 1) * Step;
		DrawLine(X + FMath::Cos(A0) * Radius, Y + FMath::Sin(A0) * Radius,
		         X + FMath::Cos(A1) * Radius, Y + FMath::Sin(A1) * Radius, Color, Thickness);
	}
}

void ASpaceFighterHUD::DrawCutsceneOverlay(const AMissionOneDirector* Director, UFont* Font, float W, float H)
{
	const float BarH = H * 0.11f * LetterboxAlpha;
	if (BarH > 1.f)
	{
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.96f), 0.f, 0.f, W, BarH);
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.96f), 0.f, H - BarH, W, BarH);
		DrawLine(0.f, BarH, W, BarH, FLinearColor(0.24f, 0.90f, 0.88f, 0.4f * LetterboxAlpha), 1.5f);
		DrawLine(0.f, H - BarH, W, H - BarH, FLinearColor(0.24f, 0.90f, 0.88f, 0.4f * LetterboxAlpha), 1.5f);
	}

	const FLinearColor Gold(1.0f, 0.86f, 0.38f, 1.f);
	const FLinearColor Cyan(0.45f, 0.94f, 0.98f, 1.f);
	const FLinearColor White(0.95f, 0.97f, 1.0f, 1.f);
	const FLinearColor Red(1.0f, 0.36f, 0.32f, 1.f);
	const FLinearColor TitleCol = Director->Phase == EMissionPhase::Defeat ? Red
		: (Director->Phase == EMissionPhase::Victory ? Cyan : Gold);

	// Keep text on the matte, clear of bright planets and weapon flashes.
	const bool bIntro = Director->Phase == EMissionPhase::IntroCutscene;
	const float Scale = FMath::Clamp(FMath::Min(W / 1440.f, H / 810.f), 0.62f, 2.f);
	if (!Director->CaptionTitle.IsEmpty())
	{
		DrawCenteredText(Director->CaptionTitle, TitleCol, W * 0.5f, H * 0.055f - Scale * 14.f, Font, 1.65f * Scale);
	}
	if (!Director->CaptionBody.IsEmpty())
	{
		TArray<FString> Lines;
		Director->CaptionBody.ParseIntoArrayLines(Lines, false);
		float StartY = H * (bIntro ? 0.945f : 0.925f) - Lines.Num() * 13.f * Scale;
		for (const FString& Line : Lines)
		{
			DrawCenteredText(Line, White, W * 0.5f, StartY, Font, 1.24f * Scale);
			StartY += 26.f * Scale;
		}
	}

	if (bIntro)
	{
		DrawRightText(TEXT("SPACE / ENTER   SKIP"), FLinearColor(0.65f, 0.77f, 0.86f, 0.9f),
		              W - 26.f * Scale, H * 0.055f - Scale * 6.f, Font, 0.8f * Scale);
	}
	else
	{
		DrawShadowedText(FString::Printf(TEXT("SCORE: %d   ·   KILLS: %d"), Director->Score, Director->Kills),
		                 Cyan, 36.f, H * 0.962f, Font, 0.88f * Scale);
		DrawRightText(Director->Phase == EMissionPhase::Victory && Director->CurrentMission < 10
		                  ? TEXT("SPACE Next Mission   ·   R Replay")
		                  : TEXT("R Replay / Retry   ·   1-9,0 Missions"),
		              Gold, W - 36.f, H * 0.962f, Font, 0.88f * Scale);
	}
}

void ASpaceFighterHUD::DrawMissionPanel(const AMissionOneDirector* Director, UFont* Font, float /*W*/)
{
	const FLinearColor PanelBg(0.03f, 0.06f, 0.10f, 0.72f);
	const FLinearColor Border(0.24f, 0.88f, 0.92f, 0.50f);
	const FLinearColor Cyan(0.42f, 0.94f, 0.98f, 1.f);
	const FLinearColor Orange(1.0f, 0.58f, 0.34f, 1.f);
	const FLinearColor Gold(1.0f, 0.84f, 0.28f, 1.f);
	const FLinearColor White(0.92f, 0.95f, 1.0f, 1.f);
	const FLinearColor Muted(0.68f, 0.78f, 0.88f, 1.f);

	int32 StAlive = 0;
	int32 StTotal = 0;
	float StPct = 0.f;
	FString StLabel;
	Director->GetObjectiveStationSummary(StAlive, StTotal, StPct, StLabel);
	const bool bShowStations = (StTotal > 0 && StAlive > 0);

	const float PW = 408.f;
	const float PH = bShowStations ? 148.f : 122.f;
	DrawRect(PanelBg, 22.f, 20.f, PW, PH);
	DrawCornerFrame(22.f, 20.f, PW, PH, Border, 14.f, 2.0f);

	DrawShadowedText(Director->MissionTitle, Cyan, 34.f, 28.f, Font, 0.90f);
	DrawShadowedText(Director->ObjectiveText, White, 34.f, 52.f, Font, 0.82f);
	if (Director->CurrentMission == 2)
	{
		DrawShadowedText(FString::Printf(TEXT("ALLIES: %d   JUMPED: %d"), Director->GetAliveAlliesCount(), Director->EscapedAllies),
		                 Cyan, 34.f, 78.f, Font, 0.82f);
	}
	else if (Director->CurrentMission == 4)
	{
		DrawShadowedText(FString::Printf(TEXT("TRANSPORTS: %d   ESC: %d"), Director->GetAliveEnemyTransportsCount(), Director->TransportsEscaped),
		                 Gold, 34.f, 78.f, Font, 0.82f);
	}
	else if (Director->CurrentMission == 7)
	{
		DrawShadowedText(FString::Printf(TEXT("SUPPLIES: %d/%d  LOST: %d/%d"),
		                                 Director->SuppliesDelivered, Director->SuppliesTotal,
		                                 Director->SuppliesLost, Director->MaxSuppliesLost),
		                 Cyan, 34.f, 78.f, Font, 0.80f);
	}
	else
	{
		DrawShadowedText(FString::Printf(TEXT("ALLIED FLEET: %d / %d"), Director->GetAliveAlliesCount(), Director->InitialAllies),
		                 Cyan, 34.f, 78.f, Font, 0.82f);
	}
	DrawShadowedText(FString::Printf(TEXT("HOSTILES: %d"), Director->GetAliveHostilesCount()),
	                 Orange, 276.f, 78.f, Font, 0.82f);
	const FString FleetLine = Director->GetReturningCount() > 0
		? FString::Printf(TEXT("RETURNING: %d   |   KILLS: %d   |   SCORE: %d"), Director->GetReturningCount(), Director->Kills, Director->Score)
		: FString::Printf(TEXT("KILLS: %d  |  SCORE: %d  |  1-9,0 Missions"), Director->Kills, Director->Score);
	DrawShadowedText(FleetLine,
	                 Muted, 34.f, 104.f, Font, 0.78f);

	if (bShowStations)
	{
		const bool bAlliedStation = (Director->CurrentMission == 6 || Director->CurrentMission == 7);
		const FString LabelText = StTotal > 1
			? FString::Printf(TEXT("%s (%d/%d)"), *StLabel, StAlive, StTotal)
			: StLabel;
		DrawShadowedText(LabelText, bAlliedStation ? Cyan : Gold, 34.f, 128.f, Font, 0.72f);
		DrawRect(FLinearColor(0.08f, 0.12f, 0.18f, 0.9f), 204.f, 130.f, 210.f, 11.f);
		DrawRect(bAlliedStation ? Cyan : Orange, 205.f, 131.f, 208.f * FMath::Clamp(StPct, 0.f, 1.f), 9.f);
	}
}

void ASpaceFighterHUD::DrawCombatIndicators(AFighterPawn* Pawn, APlayerController* PC, UFont* Font, float W, float H)
{
	const float CX = W * 0.5f;
	const float CY = H * 0.5f;
	const FLinearColor Cyan(0.38f, 0.94f, 0.96f, 0.92f);
	const FLinearColor Orange(1.0f, 0.44f, 0.28f, 0.92f);
	const FLinearColor Gold(1.0f, 0.84f, 0.28f, 0.98f);
	const FLinearColor White(0.95f, 0.98f, 1.0f, 0.95f);

	// Mouse crosshair on screen (2.5D plane aim cursor).
	const float RX = Pawn->HasMouseAim() ? Pawn->GetAimCursorScreen().X : CX;
	const float RY = Pawn->HasMouseAim() ? Pawn->GetAimCursorScreen().Y : CY;
	DrawRing(RX, RY, 13.f, 16, Cyan, 1.6f);
	DrawLine(RX - 20.f, RY, RX - 8.f, RY, Cyan, 1.4f);
	DrawLine(RX + 8.f, RY, RX + 20.f, RY, Cyan, 1.4f);
	DrawLine(RX, RY - 20.f, RX, RY - 8.f, Cyan, 1.4f);
	DrawLine(RX, RY + 8.f, RX, RY + 20.f, Cyan, 1.4f);

	// Warn about incoming homing seekers or guided rockets actively tracking the player.
	float Nearest = 19000.f;
	const AFighterProjectile* Threat = nullptr;
	for (TActorIterator<AFighterProjectile> It(GetWorld()); It; ++It)
	{
		if (!It->Tracks(Pawn)) continue;
		const float Distance = FVector::Dist2D(Pawn->GetActorLocation(), It->GetActorLocation());
		if (Distance < Nearest)
		{
			Threat = *It;
			Nearest = Distance;
		}
	}
	FVector2D Center = FVector2D::ZeroVector;
	FVector2D Incoming = FVector2D::ZeroVector;
	if (Threat && PC->ProjectWorldLocationToScreen(Pawn->GetActorLocation(), Center) &&
		PC->ProjectWorldLocationToScreen(Threat->GetActorLocation(), Incoming))
	{
		const FVector2D Dir = (Incoming - Center).GetSafeNormal();
		const FVector2D Side(-Dir.Y, Dir.X);
		const FVector2D Tip = Center + Dir * 56.f;
		const bool bIsRocket = Threat->GetRound() == EFlightRound::Rocket;
		const FLinearColor WarnCol = bIsRocket
			? FLinearColor(1.f, 0.32f, 0.08f, 0.95f)
			: FLinearColor(1.f, 0.08f, 0.45f, 0.95f);
		for (float Sign : {-1.f, 1.f})
		{
			const FVector2D Wing = Tip - Dir * 10.f + Side * (Sign * 9.f);
			DrawLine(Wing.X, Wing.Y, Tip.X, Tip.Y, WarnCol, 2.4f);
		}
		DrawCenteredText(bIsRocket ? TEXT("ROCKET") : TEXT("SEEKER"), WarnCol, Center.X, Center.Y + 64.f, Font, 0.82f);
	}

	// Hit & kill markers.
	if (Pawn->GetHitMarkerTimer() > 0.f)
	{
		const float A = FMath::Clamp(Pawn->GetHitMarkerTimer() / 0.16f, 0.f, 1.f);
		const FLinearColor HM(1.0f, 0.92f, 0.45f, A);
		DrawLine(RX - 18.f, RY - 18.f, RX - 8.f, RY - 8.f, HM, 2.2f);
		DrawLine(RX + 18.f, RY - 18.f, RX + 8.f, RY - 8.f, HM, 2.2f);
		DrawLine(RX - 18.f, RY + 18.f, RX - 8.f, RY + 8.f, HM, 2.2f);
		DrawLine(RX + 18.f, RY + 18.f, RX + 8.f, RY + 8.f, HM, 2.2f);
	}
	if (Pawn->GetKillMarkerTimer() > 0.f)
	{
		const float A = FMath::Clamp(Pawn->GetKillMarkerTimer() / 0.55f, 0.f, 1.f);
		DrawCenteredText(TEXT("TARGET DESTROYED"), FLinearColor(1.0f, 0.62f, 0.25f, A), CX, 96.f, Font, 1.0f);
	}

	if (Pawn->GetDamageFlashTimer() > 0.f)
	{
		const float A = FMath::Clamp(Pawn->GetDamageFlashTimer() / 0.22f, 0.f, 1.f) * 0.34f;
		const FLinearColor Flash(1.0f, 0.16f, 0.12f, A);
		DrawRect(Flash, 0.f, 0.f, W, 14.f);
		DrawRect(Flash, 0.f, H - 14.f, W, 14.f);
		DrawRect(Flash, 0.f, 0.f, 14.f, H);
		DrawRect(Flash, W - 14.f, 0.f, 14.f, H);
	}

	FVector CamLoc;
	FRotator CamRot;
	PC->GetPlayerViewPoint(CamLoc, CamRot);
	const FVector CamFwd = CamRot.Vector();
	const AAIShip* Locked = Pawn->GetLockedTarget();

	for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
	{
		if (It->bDestroyed || It->bArriving || It->bEscaped || It->bCutsceneShip) continue;
		const bool bHostile = It->Faction != Pawn->GetFaction();
		const bool bIsLocked = (*It == Locked);
		const FVector WorldPos = It->GetActorLocation();
		const float DistM = FVector::Dist2D(Pawn->GetActorLocation(), WorldPos) * 0.01f;
		const FLinearColor Col = bIsLocked ? Gold : (bHostile ? Orange : Cyan);

		FVector2D Screen = FVector2D::ZeroVector;
		const bool bInFront = FVector::DotProduct(CamFwd, (WorldPos - CamLoc).GetSafeNormal()) > 0.05f;
		const bool bProjected = bInFront && PC->ProjectWorldLocationToScreen(WorldPos, Screen, false);
		const float Margin = 42.f;
		const bool bOnScreen = bProjected && Screen.X >= Margin && Screen.X <= W - Margin && Screen.Y >= Margin && Screen.Y <= H - Margin;

		if (bOnScreen)
		{
			const float Size = bIsLocked ? 24.f : (It->IsStationary() ? 24.f : 10.f);
			if (!bIsLocked)
			{
				const float Offset = FMath::Min(54.f, Size + 11.f);
				DrawLine(Screen.X - 5.f, Screen.Y + Offset, Screen.X + 5.f, Screen.Y + Offset, Col, 2.f);
			}
			if (bIsLocked)
			{
				DrawCornerFrame(Screen.X - Size, Screen.Y - Size, Size * 2.f, Size * 2.f, Gold, 8.f, 1.7f);
				DrawShadowedText(FString::Printf(TEXT("%s  %.0f m"), *It->DisplayName, DistM),
				                 Gold, Screen.X - 62.f, Screen.Y - Size - 26.f, Font, 0.80f);
				const float BW = 66.f;
				const float BX = Screen.X - BW * 0.5f;
				const float BY = Screen.Y + Size + 8.f;
				const float SPct = It->MaxShield > 0.f ? FMath::Clamp(It->CurrentShield / It->MaxShield, 0.f, 1.f) : 0.f;
				const float HPct = It->MaxHull > 0.f ? FMath::Clamp(It->CurrentHull / It->MaxHull, 0.f, 1.f) : 0.f;
				DrawRect(FLinearColor(0.04f, 0.08f, 0.14f, 0.8f), BX, BY, BW, 10.f);
				DrawRect(Cyan, BX + 1.f, BY + 1.f, (BW - 2.f) * SPct, 3.5f);
				DrawRect(Orange, BX + 1.f, BY + 5.5f, (BW - 2.f) * HPct, 3.5f);

				const FVector LeadWorld = Pawn->ComputeLeadPoint(*It);
				FVector2D LeadScreen;
				if (FVector::DotProduct(CamFwd, (LeadWorld - CamLoc).GetSafeNormal()) > 0.05f
					&& PC->ProjectWorldLocationToScreen(LeadWorld, LeadScreen, false))
				{
					DrawLine(Screen.X, Screen.Y, LeadScreen.X, LeadScreen.Y, FLinearColor(1.0f, 0.84f, 0.28f, 0.42f), 1.2f);
					DrawRing(LeadScreen.X, LeadScreen.Y, 9.f, 12, Gold, 1.8f);
					DrawRect(White, LeadScreen.X - 1.5f, LeadScreen.Y - 1.5f, 3.f, 3.f);
				}
			}
		}
		else if (bHostile || bIsLocked)
		{
			FVector Local = CamRot.UnrotateVector(WorldPos - CamLoc);
			FVector2D Dir2D(Local.Y, -Local.Z);
			if (Dir2D.IsNearlyZero()) Dir2D = FVector2D(0.f, 1.f);
			Dir2D.Normalize();
			const float EdgeX = FMath::Clamp(CX + Dir2D.X * (CX - 34.f), 28.f, W - 28.f);
			const float EdgeY = FMath::Clamp(CY + Dir2D.Y * (CY - 52.f), 28.f, H - 28.f);
			const FVector2D Tip(EdgeX, EdgeY);
			const FVector2D Perp(-Dir2D.Y, Dir2D.X);
			const FVector2D L = Tip - Dir2D * 14.f + Perp * 8.f;
			const FVector2D R = Tip - Dir2D * 14.f - Perp * 8.f;
			DrawLine(L.X, L.Y, Tip.X, Tip.Y, Col, bIsLocked ? 2.6f : 1.8f);
			DrawLine(R.X, R.Y, Tip.X, Tip.Y, Col, bIsLocked ? 2.6f : 1.8f);
		}
	}
}

void ASpaceFighterHUD::DrawRadar(const AFighterPawn* Pawn, const AMissionOneDirector* Director, UFont* Font, float W, float H)
{
	const float Size = 184.f;
	const float RX = W - Size - 24.f;
	const float RY = H - Size - 44.f;
	const float RCX = RX + Size * 0.5f;
	const float RCY = RY + Size * 0.5f;
	const float RadarRange = 62000.f;
	const float Scale = (Size * 0.48f) / RadarRange;

	const FLinearColor Bg(0.02f, 0.05f, 0.09f, 0.84f);
	const FLinearColor Grid(0.20f, 0.56f, 0.64f, 0.32f);
	const FLinearColor Cyan(0.32f, 0.94f, 0.98f, 1.f);
	const FLinearColor Orange(1.0f, 0.44f, 0.28f, 1.f);
	const FLinearColor Gold(1.0f, 0.84f, 0.28f, 1.f);
	const FLinearColor White(0.95f, 0.98f, 1.0f, 1.f);

	DrawRect(Bg, RX, RY, Size, Size);
	DrawCornerFrame(RX, RY, Size, Size, Cyan, 12.f, 1.8f);
	DrawLine(RCX, RY + 6.f, RCX, RY + Size - 6.f, Grid, 1.f);
	DrawLine(RX + 6.f, RCY, RX + Size - 6.f, RCY, Grid, 1.f);
	DrawRing(RCX, RCY, Size * 0.24f, 24, Grid, 1.f);
	DrawRing(RCX, RCY, Size * 0.46f, 32, Grid, 1.f);

	// Subtle rotating scan sweep line.
	const float SweepAngle = FMath::Fmod(GetWorld()->GetTimeSeconds() * 1.4f, 2.f * PI);
	DrawLine(RCX, RCY,
	         RCX + FMath::Cos(SweepAngle) * (Size * 0.46f),
	         RCY + FMath::Sin(SweepAngle) * (Size * 0.46f),
	         FLinearColor(0.28f, 0.94f, 0.98f, 0.26f), 1.4f);

	DrawShadowedText(TEXT("RADAR  620m"), Cyan, RX + 6.f, RY - 18.f, Font, 0.72f);

	const FVector Origin = Pawn->GetActorLocation();
	auto ToRadar = [RCX, RCY, Origin, Scale, Size](const FVector& WorldPos) -> FVector2D
	{
		// Match UE overhead screen orientation: +X up, +Y right.
		const float DX = (WorldPos.Y - Origin.Y) * Scale;
		const float DY = -(WorldPos.X - Origin.X) * Scale;
		FVector2D P(DX, DY);
		const float MaxR = Size * 0.45f;
		if (P.Size() > MaxR) P = P.GetSafeNormal() * MaxR;
		return FVector2D(RCX + P.X, RCY + P.Y);
	};

	if (Director)
	{
		const FVector2D BasePt = ToRadar(Director->BaseLocation);
		DrawRing(BasePt.X, BasePt.Y, 9.f, 14, FLinearColor(0.28f, 0.76f, 0.88f, 0.55f), 1.3f);
		if (Director->CurrentMission == 2 || Director->CurrentMission == 4 || Director->CurrentMission == 7)
		{
			const FVector2D Jp = ToRadar(Director->JumpPointLocation);
			const FLinearColor JpCol = Director->CurrentMission == 4
				? FLinearColor(1.0f, 0.34f, 0.16f, 1.f)
				: (Director->CurrentMission == 7 ? FLinearColor(0.30f, 0.94f, 0.88f, 1.f) : Gold);
			DrawRing(Jp.X, Jp.Y, 7.f, 14, JpCol, 1.6f);
			DrawRing(Jp.X, Jp.Y, 11.f, 14, FLinearColor(JpCol.R, JpCol.G, JpCol.B, 0.55f), 1.2f);
		}
	}

	const AAIShip* Locked = Pawn->GetLockedTarget();
	for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
	{
		if (It->bDestroyed || It->bArriving || It->bEscaped || It->bCutsceneShip) continue;
		const FVector2D Pt = ToRadar(It->GetActorLocation());
		const bool bHostile = It->Faction != Pawn->GetFaction();
		const bool bIsLocked = (*It == Locked);
		const FLinearColor Col = bIsLocked ? Gold : (bHostile ? Orange : Cyan);

		if (It->IsStationary())
		{
			DrawRect(Col, Pt.X - 5.f, Pt.Y - 5.f, 10.f, 10.f);
			DrawRing(Pt.X, Pt.Y, 8.f, 8, Col, 1.2f);
		}
		else if (It->bIsTransport)
		{
			const FLinearColor TCol = bHostile ? Gold : FLinearColor(0.45f, 1.0f, 0.72f, 1.f);
			DrawDiamond(Pt.X, Pt.Y, 5.2f, TCol, 1.8f);
			DrawRing(Pt.X, Pt.Y, 7.5f, 10, FLinearColor(TCol.R, TCol.G, TCol.B, 0.55f), 1.0f);
		}
		else if (bHostile)
		{
			DrawTriangle(Pt.X, Pt.Y, bIsLocked ? 5.2f : 3.8f, Col, bIsLocked ? 1.8f : 1.3f);
		}
		else
		{
			DrawDiamond(Pt.X, Pt.Y, bIsLocked ? 4.8f : 3.4f, Col, bIsLocked ? 1.8f : 1.3f);
		}
	}

	// Blinking yellow powerup blips on radar (RS2 gameapp 578).
	const bool bPickupBlink = FMath::Fmod(GetWorld()->GetTimeSeconds(), 0.32f) < 0.18f;
	for (TActorIterator<ASpacePowerup> It(GetWorld()); It; ++It)
	{
		const FVector2D Pt = ToRadar(It->GetActorLocation());
		const FLinearColor PCol = bPickupBlink ? FLinearColor(1.0f, 0.96f, 0.22f, 1.f) : FLinearColor(0.58f, 0.50f, 0.08f, 1.f);
		DrawRect(PCol, Pt.X - 3.f, Pt.Y - 3.f, 6.f, 6.f);
	}

	// Player blip & facing tick.
	const FVector Fwd = Pawn->GetActorForwardVector();
	DrawLine(RCX, RCY, RCX + Fwd.Y * 14.f, RCY - Fwd.X * 14.f, White, 1.8f);
	DrawRect(White, RCX - 2.5f, RCY - 2.5f, 5.f, 5.f);
}

void ASpaceFighterHUD::DrawStatusBars(const AFighterPawn* Pawn, UFont* Font, float W, float H)
{
	const float PanelW = 416.f;
	const float PX = (W - PanelW) * 0.5f;
	const float PY = H - 110.f;

	const float Pulse = 0.5f + 0.5f * FMath::Sin(GetWorld()->GetTimeSeconds() * 9.f);
	const float ShdPct = Pawn->MaxShield > 0.f ? Pawn->CurrentShield / Pawn->MaxShield : 0.f;
	const float HullPct = Pawn->MaxHull > 0.f ? Pawn->CurrentHull / Pawn->MaxHull : 0.f;
	const float BstPct = Pawn->MaxBoost > 0.f ? Pawn->CurrentBoost / Pawn->MaxBoost : 0.f;
	const float SlvPct = Pawn->GetSalvoReadyFraction();

	const FLinearColor Bg(0.03f, 0.06f, 0.10f, 0.80f);
	const FLinearColor Border(0.24f, 0.88f, 0.92f, 0.50f);
	const FLinearColor ShieldCol = ShdPct < 0.25f ? FLinearColor::LerpUsingHSV(FLinearColor(0.28f, 0.92f, 0.98f), FLinearColor(1.0f, 0.22f, 0.20f), Pulse) : FLinearColor(0.28f, 0.92f, 0.98f, 1.f);
	const FLinearColor HullCol = HullPct < 0.30f ? FLinearColor::LerpUsingHSV(FLinearColor(1.0f, 0.46f, 0.24f), FLinearColor(1.0f, 0.12f, 0.12f), Pulse) : FLinearColor(1.0f, 0.46f, 0.24f, 1.f);
	const FLinearColor BoostCol(1.0f, 0.82f, 0.26f, 1.f);
	const FLinearColor SalvoCol = SlvPct >= 0.99f ? FLinearColor(0.45f, 1.0f, 0.56f, 1.f) : FLinearColor(0.55f, 0.72f, 0.88f, 1.f);
	const FLinearColor White(0.92f, 0.95f, 1.0f, 1.f);
	const FLinearColor Muted(0.68f, 0.78f, 0.88f, 1.f);

	DrawRect(Bg, PX, PY, PanelW, 68.f);
	DrawCornerFrame(PX, PY, PanelW, 68.f, HullPct < 0.30f ? HullCol : Border, 12.f, 1.8f);
	DrawShadowedText(FString::Printf(TEXT("%s  (%s)"), *Pawn->Callsign, *Pawn->GetCurrentShipName()),
	                 White, PX + 10.f, PY + 5.f, Font, 0.82f);
	DrawRightText(FString::Printf(TEXT("%.0f m/s%s"),
	                              Pawn->GetCurrentSpeedMs(),
	                              Pawn->IsBoosting() ? TEXT(" [BOOST]") : TEXT("")),
	              Pawn->IsBoosting() ? BoostCol : ShieldCol, PX + PanelW - 10.f, PY + 5.f, Font, 0.82f);

	auto DrawBar = [this](float X, float Y, float BW, float BH, float Pct, const FLinearColor& Fill)
	{
		DrawRect(FLinearColor(0.08f, 0.12f, 0.18f, 0.9f), X, Y, BW, BH);
		DrawRect(Fill, X + 1.f, Y + 1.f, FMath::Max(0.f, (BW - 2.f) * FMath::Clamp(Pct, 0.f, 1.f)), BH - 2.f);
	};

	const float BW = 92.f;
	const float Gap = 9.f;
	const float BX0 = PX + 10.f;
	DrawBar(BX0 + 0 * (BW + Gap), PY + 29.f, BW, 11.f, ShdPct, ShieldCol);
	DrawBar(BX0 + 1 * (BW + Gap), PY + 29.f, BW, 11.f, HullPct, HullCol);
	DrawBar(BX0 + 2 * (BW + Gap), PY + 29.f, BW, 11.f, BstPct, BoostCol);
	DrawBar(BX0 + 3 * (BW + Gap), PY + 29.f, BW, 11.f, SlvPct, SalvoCol);

	DrawShadowedText(FString::Printf(TEXT("SHD %.0f"), Pawn->CurrentShield), ShieldCol, BX0 + 0 * (BW + Gap), PY + 44.f, Font, 0.72f);
	DrawShadowedText(FString::Printf(TEXT("HULL %.0f"), Pawn->CurrentHull), HullCol, BX0 + 1 * (BW + Gap), PY + 44.f, Font, 0.72f);
	DrawShadowedText(FString::Printf(TEXT("BST %.0f"), Pawn->CurrentBoost), BoostCol, BX0 + 2 * (BW + Gap), PY + 44.f, Font, 0.72f);
	DrawShadowedText(SlvPct >= 0.99f ? TEXT("SLV RDY") : FString::Printf(TEXT("SLV %.0f%%"), SlvPct * 100.f),
	                 SalvoCol, BX0 + 3 * (BW + Gap), PY + 44.f, Font, 0.72f);

	// Bottom-left RS2 4-slot weapon strip + Double Fire indicator.
	const float WX = 22.f;
	const float WY = H - 156.f;
	const float WW = 216.f;
	const float WH = Pawn->DoubleFireTimer > 0.f ? 116.f : 94.f;
	DrawRect(Bg, WX, WY, WW, WH);
	DrawCornerFrame(WX, WY, WW, WH, Border, 10.f, 1.6f);
	struct FSlotInfo { EPilotWeaponMode Mode; const TCHAR* Name; int32 Ammo; FLinearColor Col; };
	const FSlotInfo Slots[4] = {
		{ EPilotWeaponMode::Pulse,   TEXT("[F1] PULSE"),   -1,               FLinearColor(0.28f, 0.98f, 0.88f, 1.f) },
		{ EPilotWeaponMode::Beam,    TEXT("[F2] BEAM"),    Pawn->BeamAmmo,   FLinearColor(0.28f, 0.80f, 1.0f,  1.f) },
		{ EPilotWeaponMode::Bolt,    TEXT("[F3] BOLT"),    Pawn->BoltAmmo,   FLinearColor(1.0f,  0.86f, 0.22f, 1.f) },
		{ EPilotWeaponMode::Rockets, TEXT("[F4] ROCKETS"), Pawn->RocketAmmo, FLinearColor(1.0f,  0.38f, 0.14f, 1.f) },
	};
	for (int32 I = 0; I < 4; ++I)
	{
		const float RowY = WY + 7.f + I * 21.f;
		const bool bActive = (Pawn->ActiveWeaponMode == Slots[I].Mode);
		const bool bHasAmmo = (Slots[I].Ammo != 0);
		if (bActive)
		{
			DrawRect(FLinearColor(Slots[I].Col.R, Slots[I].Col.G, Slots[I].Col.B, 0.18f + 0.12f * Pulse),
			         WX + 6.f, RowY - 1.f, WW - 12.f, 18.f);
		}
		const FLinearColor RowCol = bActive ? Slots[I].Col : (bHasAmmo ? White : FLinearColor(0.42f, 0.48f, 0.56f, 0.75f));
		DrawShadowedText(Slots[I].Name, RowCol, WX + 12.f, RowY, Font, 0.76f);
		const FString AmmoStr = Slots[I].Ammo < 0 ? TEXT("INF") : FString::FromInt(Slots[I].Ammo);
		DrawRightText(AmmoStr, RowCol, WX + WW - 12.f, RowY, Font, 0.76f);
	}
	if (Pawn->DoubleFireTimer > 0.f)
	{
		const FLinearColor Mag(1.0f, 0.26f, 0.92f, 1.f);
		DrawShadowedText(FString::Printf(TEXT("DOUBLE FIRE  %.1fs"), Pawn->DoubleFireTimer), Mag, WX + 12.f, WY + 93.f, Font, 0.76f);
	}

	if (Pawn->GetPickupBannerTimer() > 0.f && !Pawn->GetPickupBannerText().IsEmpty())
	{
		const float Alpha = FMath::Clamp(Pawn->GetPickupBannerTimer(), 0.f, 1.f);
		FLinearColor Col = Pawn->GetPickupBannerColor();
		Col.A = Alpha;
		DrawCenteredText(Pawn->GetPickupBannerText(), Col, W * 0.5f, H * 0.22f, Font, 1.25f);
	}

	DrawCenteredText(
		FString::Printf(TEXT("Mouse/A,D Turn · W/S Thrust · Q/E Strafe · Shift Boost · LMB/Space Fire · Tab/F1-F4 Wpn · RMB Salvo · P Pause · C Cam:%s · 1-9,0 Mission"),
		                Pawn->GetCameraStyle() == ECameraStyle::Tactical25D ? TEXT("2.5D") : TEXT("Chase")),
		Muted, W * 0.5f, H - 24.f, Font, 0.72f);
}

void ASpaceFighterHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas || !GEngine || !GetWorld()) return;

	UFont* Font = GEngine->GetMediumFont();
	const float W = Canvas->SizeX;
	const float H = Canvas->SizeY;

	AMissionOneDirector* Director = nullptr;
	if (TActorIterator<AMissionOneDirector> It(GetWorld()); It)
	{
		Director = *It;
	}

	const bool bCutscene = Director && Director->IsCutsceneActive();
	LetterboxAlpha = FMath::FInterpTo(LetterboxAlpha, bCutscene ? 1.f : 0.f, GetWorld()->GetDeltaSeconds(), 4.5f);

	if (bCutscene)
	{
		DrawCutsceneOverlay(Director, Font, W, H);
		LastWaveTitle.Empty();
		return;
	}

	if (Director)
	{
		DrawMissionPanel(Director, Font, W);
		if (!Director->CaptionTitle.IsEmpty() && Director->CaptionTitle != LastWaveTitle)
		{
			LastWaveTitle = Director->CaptionTitle;
			LastWaveBannerTime = 3.8f;
		}
		if (LastWaveBannerTime > 0.f)
		{
			LastWaveBannerTime = FMath::Max(0.f, LastWaveBannerTime - GetWorld()->GetDeltaSeconds());
			const float A = FMath::Clamp(LastWaveBannerTime, 0.f, 1.f);
			DrawCenteredText(Director->CaptionTitle, FLinearColor(1.0f, 0.84f, 0.32f, A), W * 0.5f, 34.f, Font, 1.25f);
			if (!Director->CaptionBody.IsEmpty())
			{
				DrawCenteredText(Director->CaptionBody, FLinearColor(0.92f, 0.96f, 1.0f, A), W * 0.5f, 64.f, Font, 0.92f);
			}
		}
	}

	if (AFighterPawn* Pawn = Cast<AFighterPawn>(GetOwningPawn()))
	{
		if (APlayerController* PC = GetOwningPlayerController())
		{
			DrawCombatIndicators(Pawn, PC, Font, W, H);
		}
		DrawRadar(Pawn, Director, Font, W, H);
		DrawStatusBars(Pawn, Font, W, H);
	}

	if (UGameplayStatics::IsGamePaused(GetWorld()))
	{
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.55f), 0.f, 0.f, W, H);
		DrawCenteredText(TEXT("PAUSED"), FLinearColor(1.0f, 0.86f, 0.36f, 1.f), W * 0.5f, H * 0.44f, Font, 2.0f);
		DrawCenteredText(TEXT("Press P to Resume"), FLinearColor(0.92f, 0.95f, 1.0f, 1.f), W * 0.5f, H * 0.51f, Font, 1.05f);
	}

	if (!Director)
	{
		ATargetShip* Nearest = nullptr;
		float BestDistSq = TNumericLimits<float>::Max();
		const FVector RefLoc = GetOwningPawn() ? GetOwningPawn()->GetActorLocation() : FVector::ZeroVector;
		for (TActorIterator<ATargetShip> It(GetWorld()); It; ++It)
		{
			const float D = FVector::DistSquared(RefLoc, It->GetActorLocation());
			if (D < BestDistSq) { BestDistSq = D; Nearest = *It; }
		}
		if (Nearest)
		{
			const float RightX = W - 300.f;
			DrawShadowedText(FString::Printf(TEXT("TARGET: %s (%.0f m)"), *Nearest->DisplayName, FMath::Sqrt(BestDistSq) * 0.01f),
			                 FLinearColor(1.0f, 0.58f, 0.38f, 1.f), RightX, 24.f, Font, 1.0f);
			if (Nearest->bDestroyed)
			{
				DrawShadowedText(TEXT("DESTROYED - Press R to Respawn"), FLinearColor(1.0f, 0.3f, 0.28f, 1.f), RightX, 54.f, Font, 0.9f);
			}
			else
			{
				const float Pct = Nearest->MaxHealth > 0.f ? FMath::Clamp(Nearest->CurrentHealth / Nearest->MaxHealth, 0.f, 1.f) : 0.f;
				DrawRect(FLinearColor(0.06f, 0.10f, 0.16f, 0.85f), RightX, 54.f, 250.f, 16.f);
				DrawRect(FLinearColor(1.0f, 0.56f, 0.32f, 1.f), RightX + 2.f, 56.f, 246.f * Pct, 12.f);
			}
		}
	}
}
