#pragma once

#include "CoreMinimal.h"
#include "Widgets/SLeafWidget.h"

class ADemolitionPlayerController;

class SDemolitionOverlay final : public SLeafWidget
{
public:
    SLATE_BEGIN_ARGS(SDemolitionOverlay) {}
        SLATE_ARGUMENT(TWeakObjectPtr<ADemolitionPlayerController>, Owner)
    SLATE_END_ARGS()
    void Construct(const FArguments& Args);
    virtual FVector2D ComputeDesiredSize(float) const override { return {1,1}; }
    virtual int32 OnPaint(const FPaintArgs&, const FGeometry&, const FSlateRect&, FSlateWindowElementList&,
                          int32, const FWidgetStyle&, bool) const override;
    virtual FReply OnMouseButtonDown(const FGeometry&, const FPointerEvent&) override;
    virtual FReply OnMouseButtonUp(const FGeometry&,const FPointerEvent&) override;
    virtual void OnMouseCaptureLost(const FCaptureLostEvent&) override { Dragging=-1; }
    virtual FReply OnMouseMove(const FGeometry&, const FPointerEvent&) override;
private:
    TWeakObjectPtr<ADemolitionPlayerController> Owner;
    mutable TMap<int32,FSlateRect> Buttons;
    int32 Hovered = -1, Dragging = -1;
    void SetSlider(FVector2D P);
    int32 ButtonAt(FVector2D P) const;
};
