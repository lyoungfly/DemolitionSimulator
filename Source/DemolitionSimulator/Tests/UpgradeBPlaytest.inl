// Standalone-only. Coordinates in UE centimetres. Use ordinary Lit viewport readback.
static void StartBeauty(UWorld* World)
{
    Controller=Cast<FPC>(World->GetFirstPlayerController());
    if (!Check(PC() && PC()->Worker && PC()->Save && PC()->Save->SlotPrefix.StartsWith(TEXT("DS_Audit_")) &&
            GDynamicRHI && !GUsingNullRHI && World->WorldType==EWorldType::Game,TEXT("isolated viewport"))) return;
    const bool Final=FParse::Param(FCommandLine::Get(),TEXT("UpgradeC"));
    Folder=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/(Final ? TEXT("UpgradeC") : TEXT("UpgradeB")));
    Visit=Account()->CurrentMap;
    auto* View=World->GetGameViewport();
    if (!Check(View && View->Viewport && View->ViewModeIndex==VMI_Lit,TEXT("lit viewport"))) return;
    const auto Size=View->Viewport->GetSizeXY();
    UE_LOG(LogTemp,Display,TEXT("DSB_VIEW %s %dx%d %s %s SM6=%d pid=%u"),*Code(),Size.X,Size.Y,
        GDynamicRHI->GetName(),*GRHIAdapterName,World->GetFeatureLevel()==ERHIFeatureLevel::SM6,FPlatformProcess::GetCurrentProcessId());
    const bool Window=FParse::Param(FCommandLine::Get(),TEXT("UpgradeBWindow"));
    if (!Window && !Check(Size==FIntPoint(1920,1080) && World->GetFeatureLevel()==ERHIFeatureLevel::SM6,TEXT("native 1080p SM6"))) return;
#if WITH_EDITOR
    FAssetCompilingManager::Get().FinishAllCompilation();
#endif
    for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
        if (It->ActorHasTag("DS_ElevatedDeck") && !Check(It->IsHidden() && !It->GetActorEnableCollision(),TEXT("deck inactive at ground spawn"))) return;
    auto Read=[](const TCHAR* Name)
    {
        auto* Var=IConsoleManager::Get().FindConsoleVariable(Name);
        return Var ? Var->GetFloat() : -999.f;
    };
    auto Values=MakeShared<FJsonObject>();
    for (const auto* Name : {TEXT("r.Shadow.Virtual.MaxPhysicalPages"),TEXT("r.Shadow.Virtual.Clipmap.FirstLevel"),
        TEXT("r.AntiAliasingMethod"),TEXT("r.Shadow.Virtual.Enable"),TEXT("r.ReflectionMethod"),
        TEXT("r.DynamicGlobalIlluminationMethod"),TEXT("r.GenerateMeshDistanceFields"),TEXT("r.Lumen.HardwareRayTracing"),
        TEXT("r.ScreenPercentage"),TEXT("r.MaxAnisotropy"),TEXT("r.Tonemapper.Sharpen"),TEXT("r.Streaming.PoolSize"),
        TEXT("r.Lumen.DiffuseIndirect.Allow"),TEXT("r.Lumen.Reflections.Allow"),TEXT("r.Lumen.TranslucencyReflections.FrontLayer.Enable")})
        Values->SetNumberField(Name,Read(Name));
    Values->SetStringField(TEXT("RHI"),GDynamicRHI->GetName());
    Values->SetStringField(TEXT("adapter"),GRHIAdapterName);
    Values->SetNumberField(TEXT("pid"),FPlatformProcess::GetCurrentProcessId());
    Values->SetNumberField(TEXT("width"),Size.X);
    Values->SetNumberField(TEXT("height"),Size.Y);
    Values->SetBoolField(TEXT("SM6"),World->GetFeatureLevel()==ERHIFeatureLevel::SM6);
    FString Json;
    FJsonSerializer::Serialize(Values,TJsonWriterFactory<>::Create(&Json));
    const bool Legacy=FParse::Param(FCommandLine::Get(),TEXT("d3d11"));
    const FString Prefix=Window ? (Final ? TEXT("Window_")+(Legacy ? FString(TEXT("DX11")) : Code()) : FString("window")) :
        (FParse::Param(FCommandLine::Get(),TEXT("DSBNoPerf")) ? Code()+TEXT("_review") : Code());
    FFileHelper::SaveStringToFile(Json,*(Folder/(Prefix+TEXT("_rhi.json"))),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    if (Window)
    {
        if (Final)
        {
            if (!Check(Size==FIntPoint(1920,1080) && !Account()->WalletGold && Account()->Entries.IsEmpty() &&
                Account()->OwnedMask==1 && Tier()==1 && !Account()->SpawnPad && Site()->Roots.Num()==Count[Map()] &&
                (Legacy ? World->GetFeatureLevel()==ERHIFeatureLevel::SM5 : World->GetFeatureLevel()==ERHIFeatureLevel::SM6),
                TEXT("clean launcher, resolution and feature level"))) return;
            Event(TEXT("clean_window"),TEXT("location=")+PC()->Worker->GetActorLocation().ToString());
        }
        After(2.f,TEXT("window"),[Final](){
            PC()->ToggleMenu();
            if (!Final) FScreenshotRequest::RequestScreenshot(Folder/TEXT("Settings_Window.png"),true,false,false,FIntRect(),true);
        });
        for (int32 Q : {1,2,0}) After(.86f,TEXT("graphics preset"),[Q,Read,Legacy](){
            PC()->AdjustSetting(55+Q,0);
            Check(Account()->VisualQuality==Q && Read(TEXT("r.ScreenPercentage"))==(Q==1?85:Q==2?70:100) &&
                Read(TEXT("r.DynamicGlobalIlluminationMethod"))==((Legacy || Q==2)?0:1),TEXT("live quality switch"));
        });
        After(.7f,TEXT("close menu"),[](){PC()->ToggleMenu();});
    }
    else
    {
        FString File=TEXT("views_b");
        FParse::Value(FCommandLine::Get(),TEXT("DSBViews="),File);
        if (!Check(File==FPaths::GetCleanFilename(File),TEXT("local shot list"))) return;
        TArray<FString> Lines;
        if (!Check(FFileHelper::LoadFileToStringArray(Lines,*(FPaths::ProjectDir()/TEXT("tools")/(File+TEXT(".csv")))),File)) return;
        auto* Camera=World->SpawnActor<ACameraActor>();
        Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
        int32 Num=0;
        for (auto& Line : Lines)
        {
            TArray<FString> P;
            Line.ParseIntoArray(P,TEXT(","),false);
            if (P.Num()!=10 || P[0]!=Code()) continue;
            const auto N=[&](int32 I){return FCString::Atod(*P[I]);};
            const FVector Eye(N(2),N(3),N(4)),Target(N(5),N(6),N(7));
            const float Fov=float(N(8));
            const FString Name=P[1];
            const bool Pad=N(9)>0;
            const bool First=Num++==0;
            const bool Sweep=Name.StartsWith(TEXT("Ring"));
            After(.07f,Name,[Camera,Eye,Target,Fov,Pad,Name](){
                if (Pad && Account()->SpawnPad!=2)
                {
                    if (!Check(PC()->TravelToPad(2),TEXT("player high work position"))) return;
                    // Temporary test entitlement only. Never write a real career slot.
                    Account()->OwnedMask=15;
                    PC()->Summon();
                    if (!Check(IsValid(PC()->Machine),TEXT("machine on lifted deck"))) return;
                }
                Camera->SetActorLocationAndRotation(Eye,(Target-Eye).Rotation());
                Camera->GetCameraComponent()->SetFieldOfView(Fov);
                PC()->SetViewTarget(Camera);
                PC()->PlayerCameraManager->SetGameCameraCutThisFrame();
                UE_LOG(LogTemp,Display,TEXT("DSB_SHOT %s eye=%s fov=%.2f"),*Name,*Eye.ToString(),Fov);
            });
            Poll(TEXT("warmup"),[First,Sweep,Frames=0](float E) mutable {
                return ++Frames>=(First ? 75 : Sweep ? 15 : 38) && E>=(First ? 4.2f : Sweep ? .63f : 1.95f);
            });
            if (First && !FParse::Param(FCommandLine::Get(),TEXT("DSBNoPerf")))
            {
                Poll(TEXT("steady moving exterior"),[Eye,Target,Camera,Last=0.,Data=TArray<FString>()](float) mutable {
                    const double Wall=FPlatformTime::Seconds();
                    if (Last>0) Data.Add(FString::Printf(TEXT("%llu,%.6f"),GFrameCounter,(Wall-Last)*1000.));
                    else
                    {
                        UE_LOG(LogTemp,Display,TEXT("DSB_SAMPLE_BEGIN"));
                        FFileHelper::SaveStringToFile(Code(),*(Folder/(Code()+TEXT(".sampling"))));
                    }
                    Last=Wall;
                    const FVector Loc=Eye+FVector(0,240*FMath::Sin(2*PI*Data.Num()/240.),0);
                    Camera->SetActorLocationAndRotation(Loc,(Target-Loc).Rotation());
                    if (Data.Num()<240) return false;
                    IFileManager::Get().Delete(*(Folder/(Code()+TEXT(".sampling"))));
                    Data.Insert(TEXT("frame,wall_ms"),0);
                    Check(FFileHelper::SaveStringArrayToFile(Data,*(Folder/(Code()+TEXT("_lumen.csv"))),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM),TEXT("save 240 frames"));
                    UE_LOG(LogTemp,Display,TEXT("DSB_SAMPLE_END"));
                    return true;
                });
                After(.78f,TEXT("resolve temporal history"),[](){});
            }
            After(.065f,TEXT("capture"),[Name](){
                FScreenshotRequest::RequestScreenshot(Folder/(Name+TEXT(".png")),false,false,false,FIntRect(),true);
            });
            Poll(TEXT("wait for png"),[Name](float E){
                return E>.22f && !FScreenshotRequest::IsScreenshotRequested() && IFileManager::Get().FileSize(*(Folder/(Name+TEXT(".png"))))>5000;
            });
        }
        if (!Check(Num>0,TEXT("camera list"))) return;
    }
    After(.6f,TEXT("end"),[](){
        UE_LOG(LogTemp,Display,TEXT("DSB_PASS %s"),*Code());
        Leaving=true;
        FPlatformMisc::RequestExitWithStatus(false,0);
    });
    Tick();
}
