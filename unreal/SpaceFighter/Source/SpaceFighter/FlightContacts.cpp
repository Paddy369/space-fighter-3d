#include "FlightDisplay.h"

#include "AIShip.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "FighterProjectile.h"
#include "GameFramework/PlayerController.h"

namespace FlightDisplay
{
    static bool Project(const FDisplay& D, const APlayerController& PC, FVector World, FVector2D& Screen)
    {
        if (!PC.ProjectWorldLocationToScreen(World,Screen,true)) return false;
        Screen /= D.Scale;
        return true;
    }

    static void Chevron(FDisplay& D, FVector2D Tip, FVector2D Dir, float Size, FLinearColor Hue)
    {
        const FVector2D Wing(-Dir.Y,Dir.X);
        for (float S : {-1.f,1.f})
        {
            const FVector2D Edge = Tip-Dir*Size+Wing*(S*Size*.68);
            D.Tri(Tip,Edge,Tip-Dir*(Size*.61),Hue);
        }
    }

    static void TargetLock(FDisplay& D, const AFighterPawn& Pawn, APlayerController& PC,
                           const AAIShip& Contact, FVector2D P, float Radius)
    {
        for (float Angle : {0.f,90.f,180.f,270.f})
        {
            D.Arc(P,Radius,Angle-20,Angle+20,Alpha(Ink,.76f),5.4f);
            D.Arc(P,Radius,Angle-20,Angle+20,Amber,2.4f);
            D.Line(P+Polar(Angle,Radius-2),P+Polar(Angle,Radius+4),Ice,1.9f);
        }
        const float LabelY = P.Y + Radius + 38.f < D.H-120.f ? P.Y+Radius+26 : P.Y-Radius-29;
        const float LabelX = FMath::Clamp(float(P.X),110.f,D.W-110.f);
        const float Dist = FVector::Dist(Pawn.GetActorLocation(),Contact.GetActorLocation())*.01f;
        D.Box(LabelX-96,LabelY-14,192,28,Alpha(Ink,.79f));
        D.Label(Contact.DisplayName,LabelX-86,LabelY-2,16,Amber,EAlign::Left,113);
        D.Label(FString::Printf(TEXT("%.0f m"),Dist),LabelX+86,LabelY-2,16,Ice,EAlign::Right,53);
        D.Meter(LabelX-96,LabelY+12,94,4,1,Contact.CurrentShield/FMath::Max(1.f,Contact.MaxShield),Cyan);
        D.Meter(LabelX+2,LabelY+12,94,4,1,Contact.CurrentHull/FMath::Max(1.f,Contact.MaxHull),Coral);

        FVector2D Lead;
        if (Project(D,PC,Pawn.ComputeLeadPoint(&Contact),Lead))
        {
            const FVector2D Dir = (Lead-P).GetSafeNormal();
            const float Distance = FVector2D::Distance(P,Lead);
            if (Distance > Radius+9)
            {
                const float Step = FMath::Max(11.f,Distance/34.f);
                for (float T=Radius+5; T<Distance-14; T+=Step)
                {
                    D.Line(P+Dir*T,P+Dir*(T+Step*.52f),Alpha(Amber,.65f),1.25f);
                }
            }
            D.Arc(Lead,7.5f,0,360,Alpha(Ink,.75f),4);
            D.Arc(Lead,7.5f,0,360,Amber,1.6f);
            D.Disc(Lead,2.1f,Ice,Ice);
        }
    }

    static void Incoming(FDisplay& D, const AFighterPawn& Pawn, APlayerController& PC, const FRotator& View)
    {
        const AFighterProjectile* Threat = nullptr;
        float Nearest = 19000.f;
        for (TActorIterator<AFighterProjectile> It(Pawn.GetWorld()); It; ++It)
        {
            if (!It->Tracks(&Pawn)) continue;
            const float Dist = FVector::Dist(Pawn.GetActorLocation(),It->GetActorLocation());
            if (Dist < Nearest)
            {
                Threat = *It;
                Nearest = Dist;
            }
        }
        FVector2D Center;
        if (!Threat || !Project(D,PC,Pawn.GetActorLocation(),Center)) return;
        const bool Rocket = Threat->GetRound() == EFlightRound::Rocket;
        const FLinearColor Hue = Rocket ? Coral : Pink;
        // A seeker can be behind the chase camera and still be closing.
        const FVector Local = View.UnrotateVector(Threat->GetActorLocation()-Pawn.GetActorLocation());
        const FVector2D Dir = FVector2D(Local.Y,-Local.Z).GetSafeNormal();
        const float Bearing = FMath::RadiansToDegrees(FMath::Atan2(Dir.Y,Dir.X));
        const float Radius = Pawn.GetCameraStyle() == ECameraStyle::Tactical25D ? 62 : 92;
        D.Arc(Center,Radius,Bearing-19,Bearing+19,Hue,3.f);
        Chevron(D,Center+Dir*(Radius+15),Dir,13,Hue);
        const float Y = FMath::Min(D.H-162.f,float(Center.Y)+Radius+36);
        D.Box(Center.X-86,Y-14,172,28,Alpha(Ink,.86f));
        D.Title(FString::Printf(TEXT("%s    %d m"),Rocket ? TEXT("ROCKET") : TEXT("SEEKER"),
                FMath::RoundToInt(Nearest*.01f)),Center.X,Y,16,Hue,EAlign::Center);
    }

    static void Reticle(FDisplay& D, const AFighterPawn& Pawn)
    {
        const FVector2D P = Pawn.HasMouseAim() ? Pawn.GetAimCursorScreen()/D.Scale : FVector2D(D.W*.5f,D.H*.5f);
        const float Hit = FMath::Clamp(Pawn.GetHitMarkerTimer()/.16f,0.f,1.f);
        for (float Angle : {0.f,90.f,180.f,270.f})
        {
            D.Arc(P,12,Angle-23,Angle+23,Alpha(Ink,.74f),3.6f);
            D.Arc(P,12,Angle-23,Angle+23,Ice,1.5f);
            D.Line(P+Polar(Angle,15),P+Polar(Angle,21),Alpha(Ink,.7f),3.8f);
            D.Line(P+Polar(Angle,15),P+Polar(Angle,21),Cyan,1.8f);
            if (Hit > 0) D.Line(P+Polar(Angle+45,10),P+Polar(Angle+45,24),Alpha(Amber,Hit),3);
        }
        D.Disc(P,2.2f,Ice,Cyan);
        if (Pawn.GetKillMarkerTimer() > 0)
        {
            const float A = FMath::Clamp(Pawn.GetKillMarkerTimer()/.28f,0.f,1.f);
            D.Fade(D.W*.5f-146,D.H*.71f-16,146,32,Alpha(Ink,0),Alpha(Ink,A*.88f));
            D.Fade(D.W*.5f,D.H*.71f-16,146,32,Alpha(Ink,A*.88f),Alpha(Ink,0));
            D.Title(TEXT("TARGET DESTROYED"),D.W*.5f,D.H*.71f,18,Alpha(Amber,A),EAlign::Center);
        }
    }

    void DrawContacts(FDisplay& D, const AFighterPawn& Pawn, APlayerController& PC)
    {
        const float W = D.W, H = D.H;
        const FVector2D Center(W*.5f,H*.5f);
        const float Flash = FMath::Clamp(Pawn.GetDamageFlashTimer()/.22f,0.f,1.f);
        if (Flash > 0)
        {
            const FLinearColor Hot = Alpha(Coral,Flash*.46f);
            const FLinearColor Cold = Alpha(Coral,0.f);
            D.Fade(0,0,102,H,Hot,Cold);
            D.Fade(W-102,0,102,H,Cold,Hot);
            D.Quad({0,0},{0,68},{W,68},{W,0},Hot,Cold);
            D.Quad({0,H},{0,H-68},{W,H-68},{W,H},Hot,Cold);
        }
        // Mark the point directly below or above the pilot in tactical view.
        const FVector Pilot = Pawn.GetActorLocation();
        FVector2D Level, Ship;
        if (Pawn.GetCameraStyle() == ECameraStyle::Tactical25D && FMath::Abs(Pilot.Z) > 400.
            && Project(D,PC,Pilot,Ship) && Project(D,PC,FVector(Pilot.X,Pilot.Y,0.),Level))
        {
            const float Distance = FVector2D::Distance(Ship,Level);
            const float Visibility = FMath::Clamp((Distance-12.f)/24.f,0.f,1.f);
            const FLinearColor Hue = Alpha(Pilot.Z > 0 ? Cyan : Amber,.85f*Visibility);
            const FVector2D Axis = (Level-Ship).GetSafeNormal();
            for (float T=19.f; T<Distance-9.f; T+=7.f)
                D.Line(Ship+Axis*T,Ship+Axis*(T+3.f),Hue,1.5f);
            D.Arc(Level,7,0,360,Alpha(Ink,.8f*Visibility),4);
            D.Arc(Level,7,0,360,Hue,1.5f);
            D.Line(Level-FVector2D(14,0),Level+FVector2D(14,0),Hue,1.3f);
        }
        FVector Camera;
        FRotator View;
        PC.GetPlayerViewPoint(Camera,View);
        const FVector Right = FRotationMatrix(View).GetUnitAxis(EAxis::Y);
        struct FEdge
        {
            FVector2D Dir;
            int32 Count = 0;
            bool Locked = false;
        };
        FEdge Edges[36]{};
        for (TActorIterator<AAIShip> It(Pawn.GetWorld()); It; ++It)
        {
            if (It->bDestroyed || It->bArriving || It->bEscaped || It->bCutsceneShip) continue;
            const bool Enemy = It->Faction != Pawn.GetFaction();
            const bool Locked = *It == Pawn.GetLockedTarget();
            const FVector World = It->GetActorLocation();
            FVector2D P;
            const bool Visible = Project(D,PC,World,P) && P.X > 26 && P.X < W-26 && P.Y > 26 && P.Y < H-26;
            if (Visible)
            {
                FVector2D Extent;
                const float Radius = Project(D,PC,World+Right*(It->GetShipLengthCm()*.53),Extent)
                    ? FMath::Clamp(float(FVector2D::Distance(P,Extent))+6.f,16.f,98.f) : 25.f;
                if (Locked)
                {
                    TargetLock(D,Pawn,PC,**It,P,FMath::Max(23.f,Radius));
                }
                else
                {
                    const FVector2D Mark = P-FVector2D(0,Radius+6.f);
                    if (Enemy) Chevron(D,Mark,{0,1},8,Coral);
                    else D.Diamond(Mark,4.2f,Cyan,1.6f);
                }
            }
            else if (Enemy || Locked)
            {
                const FVector Local = View.UnrotateVector(World-Camera);
                FVector2D Dir(Local.Y,-Local.Z);
                if (!Dir.Normalize()) Dir = FVector2D(0,1);
                const float Angle = FMath::RadiansToDegrees(FMath::Atan2(Dir.Y,Dir.X));
                FEdge& Edge = Edges[FMath::RoundToInt((Angle+180.f)/10.f)%36];
                if (!Edge.Count || Locked) Edge.Dir = Dir;
                Edge.Count++;
                Edge.Locked |= Locked;
            }
        }
        for (const FEdge& Edge : Edges)
        {
            if (!Edge.Count) continue;
            const FVector2D V = Edge.Dir;
            const double T = FMath::Min((Center.X-19)/FMath::Max(.001,FMath::Abs(V.X)),
                                        (Center.Y-16)/FMath::Max(.001,FMath::Abs(V.Y)));
            const FVector2D P = Center+V*T;
            const FLinearColor Hue = Edge.Locked ? Amber : Coral;
            Chevron(D,P,V,Edge.Locked ? 17.f : 12.f,Hue);
            if (Edge.Count > 1 || Edge.Locked) Chevron(D,P-V*9,V,10,Hue);
        }
        Incoming(D,Pawn,PC,View);
        Reticle(D,Pawn);
    }
}
