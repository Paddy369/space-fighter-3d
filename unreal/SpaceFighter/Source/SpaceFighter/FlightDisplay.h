#pragma once

#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Font.h"
#include "Engine/Texture.h"
#include "Fonts/CompositeFont.h"
#include "GlobalRenderResources.h"

class AFighterPawn;
class AMissionOneDirector;
class UCampaignRecord;
class APlayerController;

// The layout uses a 1600 x 900 safe area. Expand the long dimension on
// other displays and convert projections back into this same coordinate space.
namespace FlightDisplay
{
    const FLinearColor Ink(.0015f,.004f,.012f);
    const FLinearColor Panel(.003f,.011f,.027f);
    const FLinearColor Track(.027f,.062f,.100f);
    const FLinearColor Cyan(.045f,.80f,1.f);
    // Set for each HUD frame by UseOptions, so do not copy these into static tables.
    inline FLinearColor Mint(.055f,1.f,.56f);
    inline FLinearColor Amber(1.f,.56f,.085f);
    inline FLinearColor Coral(1.f,.104f,.064f);
    inline float SmallTextScale = 1.f;

    // The safe palette keeps friend and foe apart without relying on red against green.
    inline void UseOptions(bool bSafeColors, bool bLargeText)
    {
        Mint = bSafeColors ? FLinearColor(.12f,.42f,1.f) : FLinearColor(.055f,1.f,.56f);
        Amber = bSafeColors ? FLinearColor(1.f,.86f,.20f) : FLinearColor(1.f,.56f,.085f);
        Coral = bSafeColors ? FLinearColor(1.f,.30f,.0f) : FLinearColor(1.f,.104f,.064f);
        SmallTextScale = bLargeText ? 1.22f : 1.f;
    }
    const FLinearColor Pink(1.f,.085f,.52f);
    const FLinearColor Ice(.88f,.955f,1.f);
    const FLinearColor Muted(.36f,.51f,.65f);

    inline FLinearColor Alpha(FLinearColor Color, float Opacity)
    {
        Color.A *= Opacity;
        return Color;
    }

    inline FVector2D Polar(float Degrees, float Radius = 1.f)
    {
        float S, C;
        FMath::SinCos(&S, &C, FMath::DegreesToRadians(Degrees));
        return FVector2D(C*Radius, S*Radius);
    }

    enum class EAlign { Left, Center, Right };
    enum class EFace { Body, Display };

    class FLabel : public FCanvasTextStringViewItem
    {
    public:
        using FCanvasTextStringViewItem::FCanvasTextStringViewItem;
        using FCanvasTextStringViewItem::GetTextSize;
    };

    class FDisplay
    {
    public:
        UCanvas& Canvas;
        const float Scale;
        const float W;
        const float H;

        FDisplay(UCanvas& InCanvas, UFont* InBody, UFont* InTitle)
            : Canvas(InCanvas),
              Scale(FMath::Min(Canvas.SizeX / 1600.f, Canvas.SizeY / 900.f)),
              W(Canvas.SizeX / Scale), H(Canvas.SizeY / Scale),
              Body(InBody), TitleFace(InTitle),
              Shapes(FVector2D::ZeroVector,FVector2D::ZeroVector,FVector2D::ZeroVector,GWhiteTexture)
        {
            Shapes.BlendMode = SE_BLEND_Translucent;
            Shapes.TriangleList.Reset(1100);
        }

        // Batch all silhouettes and gradients in one translucent pass per
        // layer. Draw type at native resolution to keep small counters crisp.
        void Flush()
        {
            if (Shapes.TriangleList.Num())
            {
                Canvas.DrawItem(Shapes);
                Shapes.TriangleList.Reset();
            }
            for (const FCaption& Caption : Captions)
            {
                FLabel Item(FVector2D::ZeroVector,FStringView(Caption.Text),Font(Caption.Face,Caption.Size),Caption.Color);
                FVector2D Size = Item.GetTextSize(1.f);
                if (Caption.MaxWidth > 0 && Size.X > Caption.MaxWidth * Scale)
                {
                    const double Ratio = Caption.MaxWidth * Scale / Size.X;
                    Item.Scale = FVector2D(Ratio,Ratio);
                    Size *= Ratio;
                }
                const float Anchor = Caption.Align == EAlign::Center ? .5f : Caption.Align == EAlign::Right ? 1.f : 0.f;
                Item.Position = FVector2D(FMath::RoundToFloat(Caption.X * Scale - Anchor * Size.X),
                                          FMath::RoundToFloat(Caption.Y * Scale - Size.Y * .5));
                Item.EnableShadow(Alpha(Ink,Caption.Color.A*.95f),FVector2D(0,FMath::Max(1.f,Scale)));
                Canvas.DrawItem(Item);
            }
            Captions.Reset();
        }

        void Wrap(const FString& Value, float Size, float Width, TArray<FString>& Lines) const
        {
            Lines.Reset();
            TArray<FString> Paragraphs;
            Value.ParseIntoArrayLines(Paragraphs, true);
            const FSlateFontInfo MeasureFont = Font(EFace::Body, Size);
            const float MaxPx = Width * Scale;
            for (const FString& Para : Paragraphs)
            {
                if (Para.IsEmpty())
                {
                    Lines.Add(FString());
                    continue;
                }
                TArray<FString> Words;
                Para.ParseIntoArrayWS(Words);
                if (Words.Num() == 0)
                {
                    Lines.Add(Para);
                    continue;
                }
                FString Current = Words[0];
                for (int32 WIdx = 1; WIdx < Words.Num(); ++WIdx)
                {
                    const FString Candidate = Current + TEXT(" ") + Words[WIdx];
                    const FLabel Measure(FVector2D::ZeroVector, FStringView(Candidate), MeasureFont, Ice);
                    if (Measure.GetTextSize(1.f).X <= MaxPx)
                    {
                        Current = Candidate;
                    }
                    else
                    {
                        Lines.Add(MoveTemp(Current));
                        Current = Words[WIdx];
                    }
                }
                if (!Current.IsEmpty())
                {
                    Lines.Add(MoveTemp(Current));
                }
            }
        }

        void Label(FString Value, float X, float Y, float Size, FLinearColor Color, EAlign Align = EAlign::Left,
                   float MaxWidth = 0.f, EFace Face = EFace::Body)
        {
            if (!Value.IsEmpty() && Color.A > .01f)
            {
                Captions.Add({MoveTemp(Value),X,Y,Size,MaxWidth,Color,Align,Face});
            }
        }

        void Title(FString Value, float X, float Y, float Size, FLinearColor Color,
                   EAlign Align = EAlign::Left, float MaxWidth = 0.f)
        {
            Label(MoveTemp(Value),X,Y,Size,Color,Align,MaxWidth,EFace::Display);
        }

        void Tri(FVector2D A, FVector2D B, FVector2D C, FLinearColor CA, FLinearColor CB, FLinearColor CC)
        {
            auto& T = Shapes.TriangleList.Emplace_GetRef();
            T.V0_Pos = A * Scale;
            T.V1_Pos = B * Scale;
            T.V2_Pos = C * Scale;
            T.V0_Color = CA;
            T.V1_Color = CB;
            T.V2_Color = CC;
        }

        void Tri(FVector2D A, FVector2D B, FVector2D C, FLinearColor Color)
        {
            Tri(A,B,C,Color,Color,Color);
        }

        void Quad(FVector2D A, FVector2D B, FVector2D C, FVector2D D, FLinearColor Left, FLinearColor Right)
        {
            Tri(A,B,C,Left,Right,Right);
            Tri(C,D,A,Right,Left,Left);
        }

        void Fade(float X, float Y, float Width, float Height, FLinearColor Left, FLinearColor Right)
        {
            Quad({X,Y},{X+Width,Y},{X+Width,Y+Height},{X,Y+Height},Left,Right);
        }

        // One cell of a sheet. Shapes queued so far stay underneath it.
        void Picture(UTexture* Sheet, float X, float Y, float Width, float Height, FVector2D UV, FVector2D Size, FLinearColor Tint)
        {
            Flush();
            if (!Sheet || !Sheet->GetResource()) return;
            FCanvasTileItem Tile(FVector2D(X,Y)*Scale,Sheet->GetResource(),FVector2D(Width,Height)*Scale,UV,UV+Size,Tint);
            Tile.BlendMode = SE_BLEND_Translucent;
            Canvas.DrawItem(Tile);
        }

        void Box(float X, float Y, float Width, float Height, FLinearColor Color)
        {
            Fade(X,Y,Width,Height,Color,Color);
        }

        void Line(FVector2D A, FVector2D B, FLinearColor Color, float Thickness = 1.5f)
        {
            const FVector2D Delta = B-A;
            const FVector2D N = FVector2D(-Delta.Y,Delta.X).GetSafeNormal() * (.5 * FMath::Max(1.f/Scale,Thickness));
            Quad(A-N,A+N,B+N,B-N,Color,Color);
        }

        void Arc(FVector2D Center, float Radius, float Start, float End, FLinearColor Color, float Thickness = 1.5f)
        {
            const int32 Count = FMath::Max(2,FMath::CeilToInt((End-Start)*FMath::Sqrt(Radius)/54.f));
            FVector2D A = Center + Polar(Start,Radius);
            for (int32 I=1; I<=Count; I++)
            {
                const FVector2D B = Center + Polar(FMath::Lerp(Start,End,float(I)/Count),Radius);
                Line(A,B,Color,Thickness);
                A = B;
            }
        }

        void Disc(FVector2D Center, float Radius, FLinearColor Inner, FLinearColor Outer)
        {
            const int32 N = Radius > 20.f ? 72 : 14;
            FVector2D A = Center + FVector2D(Radius,0);
            for (int32 I=1; I<=N; ++I)
            {
                const FVector2D B = Center + Polar(360.f*I/N,Radius);
                Tri(Center,A,B,Inner,Outer,Outer);
                A = B;
            }
        }

        void Diamond(FVector2D C, float R, FLinearColor Color, float Weight = 1.6f)
        {
            const FVector2D X(R,0), Y(0,R);
            Line(C-X,C-Y,Color,Weight);
            Line(C-Y,C+X,Color,Weight);
            Line(C+X,C+Y,Color,Weight);
            Line(C+Y,C-X,Color,Weight);
        }

        float ShieldTrail = 0.f, HullTrail = 0.f, LockShieldTrail = 0.f, LockHullTrail = 0.f;
        void Meter(float X, float Y, float Width, float Height, int32 Steps, float Fraction, FLinearColor Fill,
                   float Trail = 0.f, FLinearColor TrailColor = Ice)
        {
            const float Pitch = Width/Steps;
            const float Gap = Steps > 1 ? 2.f : 0.f;
            for (int32 I=0; I<Steps; ++I)
            {
                const float Origin = X + I*Pitch;
                const float Amount = FMath::Clamp(Fraction*Steps-I,0.f,1.f);
                Box(Origin,Y,Pitch-Gap,Height,Alpha(Track, Track.A*Fill.A));
                if (Trail > Fraction)
                    Box(Origin,Y,(Pitch-Gap)*FMath::Clamp(Trail*Steps-I,0.f,1.f),Height,TrailColor);
                if (Amount > 0.f) Box(Origin,Y,(Pitch-Gap)*Amount,Height,Fill);
            }
        }

    private:
        struct FCaption
        {
            FString Text;
            float X, Y, Size, MaxWidth;
            FLinearColor Color;
            EAlign Align;
            EFace Face;
        };
        const UFont* Body;
        const UFont* TitleFace;
        FCanvasTriangleItem Shapes;
        TArray<FCaption,TInlineAllocator<48>> Captions;

        FSlateFontInfo Font(EFace Face, float Pixels) const
        {
            if (Pixels < 20.f) Pixels = FMath::Min(Pixels*SmallTextScale,20.f);
            const float Points = FMath::Max(7.f,FMath::RoundToFloat(Pixels * Scale * .75f));
            return FSlateFontInfo(Face == EFace::Display ? TitleFace : Body,Points);
        }
    };

    // Twin swept wings and a central ship, repeated in the cockpit and briefings.
    inline void Emblem(FDisplay& D, FVector2D Center, float Size, FLinearColor Color)
    {
        for (float S : {-1.f,1.f})
        {
            D.Tri(Center+FVector2D(S,-.42)*Size,Center+FVector2D(.36*S,.52)*Size,
                  Center+FVector2D(.25*S,.06)*Size,Color);
            D.Tri(Center+FVector2D(.17*S,.52)*Size,Center+FVector2D(0,-.96)*Size,
                  Center+FVector2D(0,.29)*Size,Ice);
        }
    }

    inline void DrawMenuCursor(FDisplay& D, FVector2D Center, FVector2D Mouse)
    {
        if (Mouse.X < -1500.0) return;
        const FVector2D P = Center + Mouse;
        D.Tri(P, P + FVector2D(0, 24), P + FVector2D(18, 16), Ink);
        D.Tri(P, P + FVector2D(2, 20), P + FVector2D(15, 14), Ice);
    }

    void MissionChooser(FDisplay& D, const AMissionOneDirector& M);
    void DrawComms(FDisplay& D, const UWorld& World, FVector2D At);
    void DrawEpilogue(FDisplay& D, AMissionOneDirector& M);
    void DrawCareer(FDisplay& D, const UCampaignRecord& Record, int32 Selected, FVector2D Mouse);
    void DrawNewMedals(FDisplay& D, const TArray<int32>& Won, float Top);
    void DrawLesson(FDisplay& D, const AMissionOneDirector& M);
    void DrawRefits(FDisplay& D, const AMissionOneDirector& M, float Bottom);
    void DrawContacts(FDisplay& D, const AFighterPawn& Pawn, APlayerController& PC);
    void DrawGoalMarkers(FDisplay& D, const AFighterPawn& Pawn, APlayerController& PC, const AMissionOneDirector& Mission);
    void DrawFloats(FDisplay& D, APlayerController& PC, const AMissionOneDirector& Mission);
    void DrawInstruments(FDisplay& D, const AFighterPawn& Pawn, const AMissionOneDirector* Mission);
}
