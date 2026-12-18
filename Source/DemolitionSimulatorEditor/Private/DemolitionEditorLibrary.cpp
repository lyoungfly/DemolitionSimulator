#include "DemolitionEditorLibrary.h"
#include "DemolitionGameMode.h"
#include "DestructibleAssetActor.h"
#include "DemolitionWorldSubsystem.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetImportTask.h"
#include "AssetToolsModule.h"
#include "IAssetTools.h"
#include "Editor.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "EngineUtils.h"
#include "FileHelpers.h"
#include "GameFramework/PlayerStart.h"
#include "Materials/MaterialInstanceConstant.h"
#include "Materials/Material.h"
#include "MaterialEditingLibrary.h"
#include "Materials/MaterialExpressionCustom.h"
#include "Materials/MaterialExpressionTextureSampleParameter2D.h"
#include "Materials/MaterialExpressionScalarParameter.h"
#include "Materials/MaterialExpressionVectorParameter.h"
#include "Materials/MaterialExpressionTextureCoordinate.h"
#include "Materials/MaterialExpressionWorldPosition.h"
#include "Materials/MaterialExpressionCameraPositionWS.h"
#include "Materials/MaterialExpressionFresnel.h"
#include "Materials/MaterialExpressionTime.h"
#include "PhysicsEngine/BodySetup.h"
#include "StaticMeshEditorSubsystem.h"
#include "Subsystems/EditorAssetSubsystem.h"
#include "Components/StaticMeshComponent.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/FileHelper.h"
#include "Misc/SecureHash.h"

namespace DemolitionEditor
{
    bool Destination(const FString& Path)
    {
        return Path.StartsWith(TEXT("/Game/Demolition/")) && FPackageName::IsValidLongPackageName(Path);
    }

    template<class T>
    T* PackageObject(const FString& Path)
    {
        if (!Destination(Path)) return nullptr;
        const FName Name(*FPackageName::GetLongPackageAssetName(Path));
        const FString ObjectPath = Path+TEXT(".")+Name.ToString();
        if (UObject* Existing = FindObject<UObject>(nullptr,*ObjectPath)) return Cast<T>(Existing);
        if (FPackageName::DoesPackageExist(Path)) return LoadObject<T>(nullptr,*ObjectPath);
        UPackage* Package = CreatePackage(*Path);
        T* Value = NewObject<T>(Package,Name,RF_Public|RF_Standalone|RF_Transactional);
        FAssetRegistryModule::AssetCreated(Value);
        Value->MarkPackageDirty();
        return Value;
    }

    // Interchange 5.9 disallows ../ image URIs. Stage only the referenced Exchange
    // textures beneath the GLB, preserving its BIN chunk and all original files.
    bool StageGlb(FString& Absolute, const FString& Exchange)
    {
        TArray<uint8> Bytes;
        if (!FFileHelper::LoadFileToArray(Bytes,*Absolute) || Bytes.Num() < 28) return false;
        uint32 Header[5];
        FMemory::Memcpy(Header,Bytes.GetData(),20);
        if (Header[0] != 0x46546c67 || Header[1] != 2 || Header[2] != uint32(Bytes.Num()) ||
            Header[3] > uint32(Bytes.Num()-28) || Header[4] != 0x4e4f534a) return false;
        const int32 BinOffset = 20+Header[3];
        FString Text;
        FFileHelper::BufferToString(Text,Bytes.GetData()+20,Header[3]);
        TSharedPtr<FJsonObject> Doc;
        if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Doc)) return false;
        for (const auto& Buffer : Doc->GetArrayField(TEXT("buffers")))
            if (Buffer->AsObject()->HasField(TEXT("uri"))) return false;
        const FString Stage = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("DemolitionImport"));
        IFileManager& Files = IFileManager::Get();
        if (!Files.MakeDirectory(*(Stage/TEXT("Textures")),true)) return false;
        const TArray<TSharedPtr<FJsonValue>>* Images;
        if (Doc->TryGetArrayField(TEXT("images"),Images))
        {
            for (const auto& Image : *Images)
            {
                FString Uri;
                if (!Image->AsObject()->TryGetStringField(TEXT("uri"),Uri)) continue;
                if (!FPaths::IsRelative(Uri) || !Uri.EndsWith(TEXT(".png")) || Uri.Contains(TEXT("%"))) return false;
                FString Source = FPaths::GetPath(Absolute)/Uri;
                if (!FPaths::CollapseRelativeDirectories(Source) || !FPaths::IsUnderDirectory(Source,Exchange/TEXT("Textures")) ||
                    !FPaths::FileExists(Source)) return false;
                const FString Local = TEXT("Textures")/FPaths::GetCleanFilename(Source);
                const FString Target = Stage/Local;
                if (Files.FileSize(*Target) != Files.FileSize(*Source) || Files.GetTimeStamp(*Source) > Files.GetTimeStamp(*Target))
                    if (Files.Copy(*Target,*Source) != COPY_OK) return false;
                Image->AsObject()->SetStringField(TEXT("uri"),Local);
            }
        }
        Text.Reset();
        if (!FJsonSerializer::Serialize(Doc.ToSharedRef(),TJsonWriterFactory<TCHAR,TCondensedJsonPrintPolicy<TCHAR>>::Create(&Text))) return false;
        FTCHARToUTF8 Json(*Text);
        Header[3] = Align(uint32(Json.Length()),4u);
        Header[2] = 20+Header[3]+Bytes.Num()-BinOffset;
        TArray<uint8> Staged;
        Staged.Append(reinterpret_cast<const uint8*>(Header),20);
        Staged.Append(reinterpret_cast<const uint8*>(Json.Get()),Json.Length());
        while (Staged.Num()%4) Staged.Add(32);
        Staged.Append(Bytes.GetData()+BinOffset,Bytes.Num()-BinOffset);
        Absolute = Stage/FPaths::GetCleanFilename(Absolute);
        return FFileHelper::SaveArrayToFile(Staged,*Absolute);
    }

    template<class T>
    T* Import(const FString& File, const FString& Folder)
    {
        FString Absolute = FPaths::ConvertRelativePathToFull(File);
        FPaths::NormalizeFilename(Absolute);
        FPaths::CollapseRelativeDirectories(Absolute);
        const FString Exchange = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("Exchange"));
        if (!Destination(Folder) || !FPaths::IsUnderDirectory(Absolute,Exchange) || !FPaths::FileExists(Absolute)) return nullptr;
        if (Absolute.EndsWith(TEXT(".glb")) && !StageGlb(Absolute,Exchange)) return nullptr;
        auto* Task = NewObject<UAssetImportTask>();
        Task->Filename = Absolute;
        Task->DestinationPath = Folder;
        Task->bAutomated = true;
        Task->bSave = false;
        Task->bReplaceExisting = Folder.StartsWith(TEXT("/Game/Demolition/Landmarks/")) || Folder.StartsWith(TEXT("/Game/Demolition/Equipment/"));
        Task->bAsync = false;
        FAssetToolsModule::GetModule().Get().ImportAssetTasks({Task});
        T* Result = nullptr;
        for (UObject* Object : Task->GetObjects())
        {
            if (auto* Typed = Cast<T>(Object))
            {
                if (Result && Result != Typed) return nullptr;
                Result = Typed;
            }
        }
        if (Result) UE_LOG(LogTemp,Display,TEXT("DS_IMPORT %s -> %s"),*File,*Result->GetPathName());
        return Result;
    }

    template<class T>
    T* Place(UWorld* World, const FTransform& Transform, FName Identity)
    {
        if (!World || World->WorldType != EWorldType::Editor || Identity.IsNone() || Transform.ContainsNaN()) return nullptr;
        const FName Tag(*(TEXT("Demolition.")+Identity.ToString()));
        T* Actor = nullptr;
        for (TActorIterator<T> It(World); It; ++It)
        {
            if (!It->ActorHasTag(Tag)) continue;
            if (Actor) return nullptr;
            Actor = *It;
        }
        if (!Actor)
        {
            FActorSpawnParameters Params;
            Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            Actor = World->SpawnActor<T>(T::StaticClass(),Transform,Params);
            if (!Actor) return nullptr;
            Actor->Tags.AddUnique(Tag);
            Actor->SetActorLabel(Identity.ToString());
        }
        Actor->Modify();
        Actor->SetActorTransform(Transform);
        Actor->MarkPackageDirty();
        return Actor;
    }
}

bool UDemolitionEditorLibrary::SaveAsset(UObject* Asset)
{
    if (!Asset || !GEditor || !DemolitionEditor::Destination(Asset->GetPackage()->GetName())) return false;
    Asset->MarkPackageDirty();
    return GEditor->GetEditorSubsystem<UEditorAssetSubsystem>()->SaveLoadedAsset(Asset,false);
}

bool UDemolitionEditorLibrary::SaveLevel(UWorld* World,const FString& PackagePath)
{
    if (!World || World->WorldType != EWorldType::Editor || !DemolitionEditor::Destination(PackagePath)) return false;
    if (FPackageName::DoesPackageExist(PackagePath) && World->GetPackage()->GetName() != PackagePath) return false;
    return UEditorLoadingAndSavingUtils::SaveMap(World,PackagePath);
}

UStaticMesh* UDemolitionEditorLibrary::ImportStaticMesh(const FString& SourceFile,const FString& DestinationPath,bool bCollision)
{
    if (FPaths::GetExtension(SourceFile).ToLower() != TEXT("glb")) return nullptr;
    UStaticMesh* Mesh = DemolitionEditor::Import<UStaticMesh>(SourceFile,DestinationPath);
    if (Mesh && bCollision && !EnsureCollision(Mesh)) return nullptr;
    return Mesh;
}

UTexture2D* UDemolitionEditorLibrary::ImportTexture(const FString& SourceFile,const FString& DestinationPath,FName Kind)
{
    if (Kind != "BC" && Kind != "N" && Kind != "ORM" && Kind != "Mask") return nullptr;
    auto* Texture = DemolitionEditor::Import<UTexture2D>(SourceFile,DestinationPath);
    if (!Texture) return nullptr;
    Texture->Modify();
    Texture->SRGB = Kind == "BC";
    Texture->CompressionSettings = Kind == "BC" ? TC_Default : Kind == "N" ? TC_Normalmap : TC_Masks;
    Texture->bFlipGreenChannel = Kind == "N" && !SourceFile.Contains(TEXT("NegativeY")) && !SourceFile.Contains(TEXT("DirectX"));
    Texture->PostEditChange();
    return Texture;
}

bool UDemolitionEditorLibrary::EnsureCollision(UStaticMesh* Mesh)
{
    if (!Mesh || !GEditor) return false;
    if (Mesh->GetBodySetup() && (Mesh->GetBodySetup()->AggGeom.GetElementCount() > 0 ||
        Mesh->GetBodySetup()->CollisionTraceFlag == CTF_UseComplexAsSimple)) return true;
    auto* Editor = GEditor->GetEditorSubsystem<UStaticMeshEditorSubsystem>();
    if (!Editor || !Editor->SetConvexDecompositionCollisions(Mesh,4,32,100000)) return false;
    return Mesh->GetBodySetup() && Mesh->GetBodySetup()->AggGeom.GetElementCount() > 0;
}

UDemolitionCatalog* UDemolitionEditorLibrary::BuildCatalog(const FString& JsonFile,const FString& PackagePath)
{
    auto* Staging = NewObject<UDemolitionCatalog>();
    if (!Staging->ReadJson(JsonFile)) return nullptr;
    auto* Catalog = DemolitionEditor::PackageObject<UDemolitionCatalog>(PackagePath);
    if (!Catalog) return nullptr;
    Catalog->Modify();
    for (auto& Tool : Staging->Equipment)
        for (const auto& Old : Catalog->Equipment)
            if (Old.ToolId == Tool.ToolId) Tool.Mesh = Old.Mesh;
    for (auto& Pair : Staging->Modules)
        if (const auto* Prior = Catalog->Modules.Find(Pair.Key))
        {
            Pair.Value.IntactMesh = Prior->IntactMesh;
            Pair.Value.Parts = Prior->Parts;
            Pair.Value.Materials = Prior->Materials;
        }
    Catalog->Modules = MoveTemp(Staging->Modules);
    Catalog->Equipment = MoveTemp(Staging->Equipment);
    Catalog->Version = Staging->Version;
    Catalog->SourceHash = Staging->SourceHash;
    return SaveAsset(Catalog) ? Catalog : nullptr;
}

UDataTable* UDemolitionEditorLibrary::BakeDataTable(UDemolitionCatalog* Catalog,const FString& PackagePath,bool bEquipment)
{
    if (!Catalog) return nullptr;
    auto* Table = DemolitionEditor::PackageObject<UDataTable>(PackagePath);
    if (!Table) return nullptr;
    Table->Modify();
    if (Table->GetRowStruct()) Table->EmptyTable();
    Table->RowStruct = bEquipment ? FEquipmentSpec::StaticStruct() : FAssetSpec::StaticStruct();
    if (bEquipment) for (const auto& T : Catalog->Equipment) Table->AddRow(T.ToolId,T);
    else for (const auto& Pair : Catalog->Modules) Table->AddRow(Pair.Key,Pair.Value);
    return SaveAsset(Table) ? Table : nullptr;
}

bool UDemolitionEditorLibrary::SetEquipmentMesh(UDemolitionCatalog* Catalog,FName Node,UStaticMesh* Mesh)
{
    if (!Catalog || !Mesh) return false;
    Catalog->Modify();
    for (auto& Tool : Catalog->Equipment)
        if (Tool.Tier < 4 && Tool.ToolId == Node) { Tool.Mesh = Mesh; return true; }
    if (Node != "Chassis" && Node != "Cab" && Node != "Boom" && Node != "Stick" && Node != "Bucket") return false;
    Catalog->VehicleMeshes.Add(Node,Mesh);
    return true;
}

UMaterial* UDemolitionEditorLibrary::CreateMasterMaterial(const FString& PackagePath,bool bGlass)
{
    using Edit = UMaterialEditingLibrary;
    auto* M = DemolitionEditor::PackageObject<UMaterial>(PackagePath);
    if (!M) return nullptr;
    M->Modify();
    Edit::DeleteAllMaterialExpressions(M);
    M->BlendMode = bGlass ? BLEND_Translucent : BLEND_Opaque;
    M->TwoSided = bGlass;
    if (bGlass) M->TranslucencyLightingMode = TLM_SurfacePerPixelLighting;
    auto Scalar = [&](FName Name, float Default, int32 Y)
    {
        auto* E = CastChecked<UMaterialExpressionScalarParameter>(Edit::CreateMaterialExpression(M,UMaterialExpressionScalarParameter::StaticClass(),-780,Y));
        E->ParameterName = Name;
        E->DefaultValue = Default;
        return E;
    };
    auto Texture = [&](FName Name, const TCHAR* Default, EMaterialSamplerType Sampler, int32 Y)
    {
        auto* E = CastChecked<UMaterialExpressionTextureSampleParameter2D>(Edit::CreateMaterialExpression(M,UMaterialExpressionTextureSampleParameter2D::StaticClass(),-1120,Y));
        E->ParameterName = Name;
        E->Texture = LoadObject<UTexture2D>(nullptr,Default);
        E->SamplerType = Sampler;
        return E;
    };
    auto* BC = Texture("BaseColor",TEXT("/Engine/EngineResources/WhiteSquareTexture.WhiteSquareTexture"),SAMPLERTYPE_Color,-450);
    auto* Normal = Texture("Normal",TEXT("/Engine/EngineMaterials/DefaultNormal.DefaultNormal"),SAMPLERTYPE_Normal,50);
    // A mask sampler cannot use the engine's sRGB white texture even as a default.
    auto* Packed = DemolitionEditor::PackageObject<UTexture2D>(TEXT("/Game/Demolition/Data/T_DefaultORM"));
    if (!Packed) return nullptr;
    if (!Packed->Source.IsValid())
    {
        TArray<FColor> Pixels;
        Pixels.Init(FColor(255,154,0,255),16);
        Packed->Source.Init(4,4,1,1,TSF_BGRA8,reinterpret_cast<const uint8*>(Pixels.GetData()));
        Packed->SRGB = false;
        Packed->CompressionSettings = TC_Masks;
        Packed->PostEditChange();
        if (!SaveAsset(Packed)) return nullptr;
    }
    auto* ORM = Texture("ORM",*Packed->GetPathName(),SAMPLERTYPE_Masks,430);
    auto* Color = CastChecked<UMaterialExpressionVectorParameter>(Edit::CreateMaterialExpression(M,UMaterialExpressionVectorParameter::StaticClass(),-790,-550));
    Color->ParameterName = TEXT("Color");
    Color->DefaultValue = FLinearColor::White;
    auto* UV = Edit::CreateMaterialExpression(M,UMaterialExpressionTextureCoordinate::StaticClass(),-750,-260);
    if (PackagePath.StartsWith(TEXT("/Game/Demolition/Landmarks/")) &&
        FPackageName::DoesPackageExist(TEXT("/Game/Demolition/Landmarks/Textures/T_Macro_Variation")))
    {
#include "WeatheredSurfaces.inl"
    }
    auto* Tint = CastChecked<UMaterialExpressionCustom>(Edit::CreateMaterialExpression(M,UMaterialExpressionCustom::StaticClass(),-400,-360));
    Tint->Description = TEXT("Fracture veins and contact flash");
    Tint->OutputType = CMOT_Float3;
    Tint->Code = TEXT("float2 p=tc*9; float2 q=frac(p+0.14*sin(p.yx*3.1)+0.04*sin(p.yx*12.7)); ")
        TEXT("float edge=min(min(q.x,1-q.x),min(q.y,1-q.y)); float crack=(1-smoothstep(.004,.024,edge))*saturate(wear*2); ")
        TEXT("return lerp(albedo*pigment*(1-0.83*crack),float3(1,1,1),saturate(flash));");
    Tint->Inputs.Reset();
    auto Pin = [&](FName Name,UMaterialExpression* Source)
    {
        auto& Input = Tint->Inputs.AddDefaulted_GetRef();
        Input.InputName = Name;
        Input.Input.Connect(0,Source);
    };
    Pin("albedo",BC);
    Pin("pigment",Color);
    Pin("tc",UV);
    Pin("wear",Scalar("Damage",0,-85));
    Pin("flash",Scalar("HitFlash",0,48));
    if (!BC->Texture || !Normal->Texture || !ORM->Texture ||
        !Edit::ConnectMaterialProperty(Tint,TEXT(""),MP_BaseColor) ||
        !Edit::ConnectMaterialProperty(Normal,TEXT(""),MP_Normal) ||
        !Edit::ConnectMaterialProperty(ORM,TEXT("R"),MP_AmbientOcclusion) ||
        !Edit::ConnectMaterialProperty(ORM,TEXT("G"),MP_Roughness) ||
        !Edit::ConnectMaterialProperty(ORM,TEXT("B"),MP_Metallic)) return nullptr;
    if (bGlass && (!Edit::ConnectMaterialProperty(Scalar("Opacity",.22f,222),TEXT(""),MP_Opacity) ||
        !Edit::ConnectMaterialProperty(Scalar("Specular",.82f,343),TEXT(""),MP_Specular))) return nullptr;
    if (PackagePath.StartsWith(TEXT("/Game/Demolition/Landmarks/")))
    {
        auto* Detail = Texture("DetailMask",*Packed->GetPathName(),SAMPLERTYPE_Masks,850);
        auto* Emission = CastChecked<UMaterialExpressionCustom>(Edit::CreateMaterialExpression(M,UMaterialExpressionCustom::StaticClass(),-380,660));
        Emission->Description = TEXT("Gilded relief and luminaire highlights");
        Emission->OutputType = CMOT_Float3;
        Emission->Code = TEXT("return albedo * (glow + relief * saturate(detail.r));");
        Emission->Inputs.Reset();
        auto Wire = [&](FName Key,UMaterialExpression* Expr)
        {
            auto& Input = Emission->Inputs.AddDefaulted_GetRef();
            Input.InputName = Key;
            Input.Input.Connect(0,Expr);
        };
        Wire("albedo",BC);
        Wire("glow",Scalar("Glow",0,600));
        Wire("relief",Scalar("Relief",0,730));
        Wire("detail",Detail);
        if (!Edit::ConnectMaterialProperty(Emission,TEXT(""),MP_EmissiveColor)) return nullptr;
    }
    M->PostEditChange();
    const TArray<FString> Errors = Edit::RecompileMaterial(M);
    for (const auto& Error : Errors) UE_LOG(LogTemp,Error,TEXT("Demolition material: %s"),*Error);
    if (Errors.Num()) return nullptr;
    return M;
}

UMaterialInstanceConstant* UDemolitionEditorLibrary::CreatePbrInstance(const FString& PackagePath,UMaterialInterface* Parent,
    UTexture2D* BaseColor,UTexture2D* Normal,UTexture2D* Orm,float Opacity)
{
    if (!Parent || !BaseColor || !Normal || !Orm) return nullptr;
    auto* MI = DemolitionEditor::PackageObject<UMaterialInstanceConstant>(PackagePath);
    if (!MI) return nullptr;
    using Edit = UMaterialEditingLibrary;
    MI->Modify();
    Edit::SetMaterialInstanceParent(MI,Parent);
    if (!Edit::SetMaterialInstanceTextureParameterValue(MI,"BaseColor",BaseColor) ||
        !Edit::SetMaterialInstanceTextureParameterValue(MI,"Normal",Normal) ||
        !Edit::SetMaterialInstanceTextureParameterValue(MI,"ORM",Orm)) return nullptr;
    if (Parent->GetBlendMode() == BLEND_Translucent)
        Edit::SetMaterialInstanceScalarParameterValue(MI,"Opacity",FMath::Clamp(Opacity,0.f,1.f));
    Edit::UpdateMaterialInstance(MI);
    return MI;
}

bool UDemolitionEditorLibrary::BindMaterial(UStaticMesh* Mesh,FName SlotName,UMaterialInterface* Material)
{
    if (!Mesh || !Material || SlotName.IsNone()) return false;
    const int32 I = Mesh->GetMaterialIndex(SlotName);
    if (I == INDEX_NONE) return false;
    Mesh->Modify();
    Mesh->SetMaterial(I,Material);
    Mesh->PostEditChange();
    return Mesh->GetMaterial(I) == Material;
}

ADestructibleAssetActor* UDemolitionEditorLibrary::SpawnAsset(UWorld* World,UDemolitionCatalog* Catalog,FName StableId,FName TypeId,
    const FTransform& Transform,UStaticMesh* Mesh,const TArray<UStaticMesh*>& Parts,const TArray<int32>& Weights,const TArray<FTransform>& LocalTransforms)
{
    if (!World || !Mesh || !Catalog || StableId.IsNone() || !Catalog->Modules.Contains(TypeId) || Parts.IsEmpty()) return nullptr;
    FAssetSpec Spec = Catalog->Modules.FindChecked(TypeId);
    Spec.Materials.Reset();
    for (const FStaticMaterial& Mat : Mesh->GetStaticMaterials()) Spec.Materials.Add(Mat.MaterialInterface.Get());
    Spec.Parts.Reset();
    for (UStaticMesh* Part : Parts)
    {
        if (!Part || !EnsureCollision(Part)) return nullptr;
        Spec.Parts.Add(Part);
    }
    if (Weights.Num()) Spec.ZoneWeights = Weights;
    Spec.PartTransforms = LocalTransforms;
    if (!Spec.IsValidSpec() || !EnsureCollision(Mesh)) return nullptr;
    for (TActorIterator<ADestructibleAssetActor> It(World); It; ++It)
        if (It->StableId == StableId && !It->ActorHasTag(FName(*(TEXT("Demolition.")+StableId.ToString())))) return nullptr;
    auto* Actor = DemolitionEditor::Place<ADestructibleAssetActor>(World,Transform,StableId);
    if (Actor) Actor->Configure(StableId,Spec,Mesh);
    return Actor;
}

bool UDemolitionEditorLibrary::SetSupports(ADestructibleAssetActor* Lower,const TArray<ADestructibleAssetActor*>& Uppers,int32 CollapseDamage)
{
    if (!Lower || CollapseDamage <= 0) return false;
    for (auto* A : Uppers) if (!A || A == Lower || A->GetWorld() != Lower->GetWorld()) return false;
    Lower->Modify();
    Lower->SupportedDependents.Reset();
    for (auto* A : Uppers) Lower->SupportedDependents.AddUnique(A);
    Lower->CollapseDamage = CollapseDamage;
    return true;
}

AStaticMeshActor* UDemolitionEditorLibrary::SpawnBackground(UWorld* World,FName Id,UStaticMesh* Mesh,const FTransform& Transform,bool bSolid)
{
    if (!Mesh) return nullptr;
    auto* Actor = DemolitionEditor::Place<AStaticMeshActor>(World,Transform,Id);
    if (Actor)
    {
        auto* C = Actor->GetStaticMeshComponent();
        C->Modify();
        C->SetStaticMesh(Mesh);
        C->SetCollisionProfileName(TEXT("BlockAll"));
        C->SetCollisionObjectType(ECC_WorldStatic);
        C->SetCollisionEnabled(bSolid ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
        C->SetCollisionResponseToChannel(DemolitionTrace,bSolid ? ECR_Block : ECR_Ignore);
    }
    return Actor;
}

ADemolitionWorkPad* UDemolitionEditorLibrary::SpawnWorkPad(UWorld* World,int32 Index,const FTransform& GroundTransform,bool bVehicle)
{
    if (Index < 0 || Index > 2) return nullptr;
    const FName Id(*FString::Printf(TEXT("Pad_%d_%d"),Index,int32(bVehicle)));
    auto* Pad = DemolitionEditor::Place<ADemolitionWorkPad>(World,GroundTransform,Id);
    if (Pad) { Pad->Index = Index; Pad->bVehicle = bVehicle; }
    return Pad;
}

APlayerStart* UDemolitionEditorLibrary::SpawnPlayerStart(UWorld* World,const FTransform& Transform)
{
    return DemolitionEditor::Place<APlayerStart>(World,Transform,TEXT("WorkerStart"));
}

ADemolitionWorkPad* UDemolitionEditorLibrary::SpawnExcavatorStart(UWorld* World,int32 Index,const FTransform& GroundTransform)
{
    return SpawnWorkPad(World,Index,GroundTransform,true);
}

// Tuning does not change prices, zone weights or placement. Preserve the career
// compatibility hash and all 230 prototype/placement records from the map bake.
bool UDemolitionEditorLibrary::RefreshEquipment(UDemolitionCatalog* Catalog)
{
    auto* Source = NewObject<UDemolitionCatalog>();
    if (!Catalog || !Source->ReadJson(UDemolitionCatalog::SourceFile()) || Catalog->Equipment.Num()!=4) return false;
    Catalog->Modify();
    for (int32 I=0; I<4; ++I)
    {
        auto Row=Source->Equipment[I];
        if (Row.ToolId!=Catalog->Equipment[I].ToolId || Row.PriceGold!=Catalog->Equipment[I].PriceGold) return false;
        Row.Mesh=Catalog->Equipment[I].Mesh;
        Catalog->Equipment[I]=Row;
    }
    return SaveAsset(Catalog) && BakeDataTable(Catalog,TEXT("/Game/Demolition/Data/DT_Equipment"),true);
}
