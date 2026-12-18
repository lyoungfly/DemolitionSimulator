#include "DemolitionEditorLibrary.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "MeshDescription.h"
#include "StaticMeshAttributes.h"
#include "StaticMeshCompiler.h"
#include "Misc/FileHelper.h"
#include "PhysicsEngine/BodySetup.h"
#include "Serialization/JsonSerializer.h"

// Exchange is a fixed GLB 2.0 subset. Preserve the exporter’s split corners, UV0,
// UV1 and topology IDs, and never let an importer generate a texture per GLB.
namespace
{
    struct FExchangeData
    {
        TArray<uint8> File;
        TSharedPtr<FJsonObject> Doc;
        const uint8* Bin = nullptr;
        int32 Bytes = 0;

        bool Load(const FString& Source)
        {
            FString Name = FPaths::ConvertRelativePathToFull(Source);
            FPaths::NormalizeFilename(Name);
            if (!FPaths::CollapseRelativeDirectories(Name) ||
                !FPaths::IsUnderDirectory(Name,FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("Exchange"))) ||
                !Name.EndsWith(TEXT(".glb")) || !FFileHelper::LoadFileToArray(File,*Name) || File.Num() < 28) return false;
            uint32 H[5];
            FMemory::Memcpy(H,File.GetData(),20);
            if (H[0]!=0x46546c67 || H[1]!=2 || H[2]!=uint32(File.Num()) || H[3]>H[2]-28 ||
                H[3]%4 || H[4]!=0x4e4f534a) return false;
            FString Text;
            FFileHelper::BufferToString(Text,File.GetData()+20,H[3]);
            Bytes = File.Num()-28-H[3];
            Bin = File.GetData()+28+H[3];
            uint32 Chunk[2];
            FMemory::Memcpy(Chunk,Bin-8,8);
            return Chunk[0]==uint32(Bytes) && Chunk[1]==0x004e4942 &&
                FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Doc) &&
                Doc->GetArrayField(TEXT("buffers")).Num()==1 &&
                !Doc->GetArrayField(TEXT("buffers"))[0]->AsObject()->HasField(TEXT("uri"));
        }

        template<class T>
        const T* Read(int32 Index,int32 Count) const
        {
            const auto& A = Doc->GetArrayField(TEXT("accessors"));
            const auto& V = Doc->GetArrayField(TEXT("bufferViews"));
            if (!A.IsValidIndex(Index)) return nullptr;
            const auto Acc = A[Index]->AsObject();
            const int32 I = Acc->GetIntegerField(TEXT("bufferView"));
            if (!V.IsValidIndex(I) || Acc->GetIntegerField(TEXT("count"))!=Count ||
                Acc->GetIntegerField(TEXT("componentType"))!=(std::is_same_v<T,uint32> ? 5125 : 5126)) return nullptr;
            const auto View = V[I]->AsObject();
            const int32 Offset = View->GetIntegerField(TEXT("byteOffset"));
            const int64 Length = int64(Count)*sizeof(T);
            if (Offset < 0 || Offset%4 || Length!=View->GetIntegerField(TEXT("byteLength")) || Offset+Length>Bytes ||
                View->HasField(TEXT("byteStride")) || Acc->HasField(TEXT("byteOffset"))) return nullptr;
            return reinterpret_cast<const T*>(Bin+Offset);
        }
    };

    FVector3f Axes(const FVector& V) { return FVector3f(V.X,V.Z,V.Y); }
}

UStaticMesh* UDemolitionEditorLibrary::ImportLandmark(const FString& SourceFile,const FString& PackagePath,
    const TArray<UMaterialInterface*>& Bindings,const TArray<FVector>& Hull)
{
    FExchangeData Data;
    if ((!PackagePath.StartsWith(TEXT("/Game/Demolition/Landmarks/")) && !PackagePath.StartsWith(TEXT("/Game/Demolition/Equipment/"))) ||
        !FPackageName::IsValidLongPackageName(PackagePath) || !Data.Load(SourceFile)) return nullptr;
    const auto& Mats = Data.Doc->GetArrayField(TEXT("materials"));
    const auto& Nodes = Data.Doc->GetArrayField(TEXT("nodes"));
    const auto& Meshes = Data.Doc->GetArrayField(TEXT("meshes"));
    const auto& Access = Data.Doc->GetArrayField(TEXT("accessors"));
    if (Bindings.IsEmpty() || Bindings.Num()!=Mats.Num() || Meshes.IsEmpty()) return nullptr;
    FMeshDescription Desc;
    FStaticMeshAttributes Attr(Desc);
    Attr.Register();
    auto Pos = Attr.GetVertexPositions();
    auto Normals = Attr.GetVertexInstanceNormals();
    auto Tangents = Attr.GetVertexInstanceTangents();
    auto Signs = Attr.GetVertexInstanceBinormalSigns();
    auto UVs = Attr.GetVertexInstanceUVs();
    UVs.SetNumChannels(2);
    auto SlotNames = Attr.GetPolygonGroupMaterialSlotNames();
    TArray<FStaticMaterial> Slots;
    TArray<FPolygonGroupID> Groups;
    for (int32 I=0; I<Mats.Num(); ++I)
    {
        if (!Bindings[I]) return nullptr;
        const FName Name(*Mats[I]->AsObject()->GetStringField(TEXT("name")));
        const auto Group = Desc.CreatePolygonGroup();
        SlotNames[Group] = Name;
        Groups.Add(Group);
        FStaticMaterial& Slot = Slots.Emplace_GetRef(Bindings[I],Name);
        Slot.ImportedMaterialSlotName = Name;
        Slot.UVChannelData = FMeshUVChannelInfo(100.f);
    }
    TArray<FTransform> Parents;
    Parents.Init(FTransform::Identity,Nodes.Num());
    Desc.SuspendPolygonGroupIndexing();
    Desc.SuspendVertexInstanceIndexing();
    Desc.SuspendEdgeIndexing();
    int32 Triangles = 0;
    for (int32 NodeIndex=0; NodeIndex<Nodes.Num(); ++NodeIndex)
    {
        const auto Node = Nodes[NodeIndex]->AsObject();
        const auto& T = Node->GetArrayField(TEXT("translation"));
        const auto& Q = Node->GetArrayField(TEXT("rotation"));
        if (T.Num()!=3 || Q.Num()!=4 || Node->HasField(TEXT("scale")) || Node->HasField(TEXT("matrix"))) return nullptr;
        const FTransform Local(FQuat(Q[0]->AsNumber(),Q[1]->AsNumber(),Q[2]->AsNumber(),Q[3]->AsNumber()).GetNormalized(),
            FVector(T[0]->AsNumber(),T[1]->AsNumber(),T[2]->AsNumber()));
        const FTransform Pose = Local*Parents[NodeIndex];
        const TArray<TSharedPtr<FJsonValue>>* Children;
        if (Node->TryGetArrayField(TEXT("children"),Children)) for (const auto& Child : *Children)
        {
            const int32 Id = int32(Child->AsNumber());
            if (Id<=NodeIndex || !Parents.IsValidIndex(Id)) return nullptr;
            Parents[Id]=Pose;
        }
        int32 M;
        if (!Node->TryGetNumberField(TEXT("mesh"),M)) continue;
        if (!Meshes.IsValidIndex(M)) return nullptr;
        TMap<uint32,FVertexID> Topology;
        for (const auto& P : Meshes[M]->AsObject()->GetArrayField(TEXT("primitives")))
        {
            const auto Prim = P->AsObject();
            const auto& A = Prim->GetObjectField(TEXT("attributes"));
            const int32 Slot = Prim->GetIntegerField(TEXT("material"));
            const int32 Index = Prim->GetIntegerField(TEXT("indices"));
            if (!Groups.IsValidIndex(Slot) || !Access.IsValidIndex(Index) || Prim->GetIntegerField(TEXT("mode"))!=4) return nullptr;
            const int32 N = Access[Index]->AsObject()->GetIntegerField(TEXT("count"));
            if (N<3 || N%3 || N>3000000) return nullptr;
            auto* Idx = Data.Read<uint32>(Index,N);
            auto* Points = Data.Read<FVector3f>(A->GetIntegerField(TEXT("POSITION")),N);
            auto* Ns = Data.Read<FVector3f>(A->GetIntegerField(TEXT("NORMAL")),N);
            auto* U0 = Data.Read<FVector2f>(A->GetIntegerField(TEXT("TEXCOORD_0")),N);
            auto* U1 = Data.Read<FVector2f>(A->GetIntegerField(TEXT("TEXCOORD_1")),N);
            auto* IDs = Data.Read<float>(A->GetIntegerField(TEXT("_TOPOLOGY")),N);
            if (!Idx || !Points || !Ns || !U0 || !U1 || !IDs) return nullptr;
            Desc.ReserveNewVertexInstances(N);
            Desc.ReserveNewTriangles(N/3);
            Desc.ReserveNewPolygons(N/3);
            Desc.ReserveNewEdges(N);
            Desc.ReserveNewVertices(N/2);
            for (int32 I=0; I<N; I+=3)
            {
                FVertexInstanceID Corners[3];
                FVector3f V[3];
                for (int32 J=0; J<3; ++J)
                {
                    const int32 K = I+J;
                    if (Idx[K]!=uint32(K)) return nullptr;
                    V[J]=Axes(Pose.TransformPosition(FVector(Points[K])))*100.f;
                    if (V[J].ContainsNaN() || Ns[K].ContainsNaN() || U0[K].ContainsNaN() || U1[K].ContainsNaN()) return nullptr;
                    if (!(IDs[K] >= 0 && IDs[K] < 16777216 && IDs[K] == float(uint32(IDs[K])))) return nullptr;
                    const uint32 TopoId = uint32(IDs[K]);
                    FVertexID* Vertex = Topology.Find(TopoId);
                    if (!Vertex)
                    {
                        Vertex = &Topology.Add(TopoId,Desc.CreateVertex());
                        Pos[*Vertex]=V[J];
                    }
                    const auto Corner = Desc.CreateVertexInstance(*Vertex);
                    Corners[J] = Corner;
                    Normals[Corner] = Axes(Pose.TransformVectorNoScale(FVector(Ns[K]))).GetSafeNormal();
                    UVs.Set(Corner,0,U0[K]);
                    UVs.Set(Corner,1,U1[K]);
                }
                const FVector2f U = U0[I+1]-U0[I], W = U0[I+2]-U0[I];
                const float Hand = U.X*W.Y-U.Y*W.X < 0 ? -1.f : 1.f;
                const FVector3f X = ((V[1]-V[0])*W.Y-(V[2]-V[0])*U.Y)*Hand;
                const FVector3f Y = ((V[2]-V[0])*U.X-(V[1]-V[0])*W.X)*Hand;
                for (auto C : Corners)
                {
                    FVector3f Normal = Normals[C];
                    FVector3f Tangent = (X - Normal*(X|Normal)).GetSafeNormal();
                    if (Tangent.IsNearlyZero())
                    {
                        FVector3f Other;
                        Normal.FindBestAxisVectors(Tangent,Other);
                    }
                    Tangents[C] = Tangent;
                    Signs[C] = ((Normal^Tangent)|Y)<0 ? -1.f : 1.f;
                }
                Desc.CreateTriangle(Groups[Slot],MakeArrayView(Corners));
                ++Triangles;
            }
        }
    }
    Desc.ResumePolygonGroupIndexing();
    Desc.ResumeVertexInstanceIndexing();
    Desc.ResumeEdgeIndexing();
    if (!Triangles || (!Hull.IsEmpty() && Hull.Num()<4)) return nullptr;
    const FString Name = FPackageName::GetLongPackageAssetName(PackagePath);
    const FString ObjectPath = PackagePath+TEXT(".")+Name;
    UStaticMesh* Mesh = FindObject<UStaticMesh>(nullptr,*ObjectPath);
    if (!Mesh && FPackageName::DoesPackageExist(PackagePath))
    {
        Mesh=LoadObject<UStaticMesh>(nullptr,*ObjectPath);
        if (!Mesh) return nullptr;
    }
    if (!Mesh)
    {
        Mesh=NewObject<UStaticMesh>(CreatePackage(*PackagePath),FName(*Name),RF_Public|RF_Standalone|RF_Transactional);
        FAssetRegistryModule::AssetCreated(Mesh);
    }
    Mesh->Modify();
    Mesh->SetNumSourceModels(1);
    Mesh->SetStaticMaterials(Slots);
    Mesh->GetSectionInfoMap().Clear();
    Mesh->GetOriginalSectionInfoMap().Clear();
    FMeshBuildSettings& Build = Mesh->GetSourceModel(0).BuildSettings;
    Build.bRecomputeNormals=false;
    Build.bRecomputeTangents=false;
    Build.bGenerateLightmapUVs=false;
    Build.bRemoveDegenerates=false;
    Build.bUseFullPrecisionUVs=true;
    Build.bBuildReversedIndexBuffer=false;
    Mesh->SetLightMapCoordinateIndex(1);
    Mesh->CreateMeshDescription(0,MoveTemp(Desc));
    UStaticMesh::FCommitMeshDescriptionParams Commit;
    Commit.bUseHashAsGuid=true;
    Mesh->CommitMeshDescription(0,Commit);
    Mesh->CreateBodySetup();
    UBodySetup* Body = Mesh->GetBodySetup();
    Body->RemoveSimpleCollision();
    Body->CollisionTraceFlag = Hull.IsEmpty() ? CTF_UseComplexAsSimple : CTF_UseSimpleAndComplex;
    if (!Hull.IsEmpty())
    {
        auto& Convex = Body->AggGeom.ConvexElems.AddDefaulted_GetRef();
        Convex.VertexData = Hull;
        Convex.UpdateElemBox();
    }
    Body->InvalidatePhysicsData();
    Mesh->Build(true);
    FStaticMeshCompilingManager::Get().FinishCompilation({Mesh});
    Mesh->ClearMeshDescription(0);
    Mesh->MarkPackageDirty();
    if (InspectLandmark(Mesh,!Hull.IsEmpty())<=0)
    {
        UE_LOG(LogTemp,Error,TEXT("Landmark build failed %s LODs=%d hulls=%d"),*SourceFile,Mesh->GetNumLODs(),Body->AggGeom.ConvexElems.Num());
        return nullptr;
    }
    return Mesh;
}

int32 UDemolitionEditorLibrary::InspectLandmark(UStaticMesh* Mesh,bool bFragment)
{
    if (!Mesh || !Mesh->GetBodySetup() || Mesh->GetNumLODs()<1 || Mesh->GetNumTexCoords(0)<2 ||
        Mesh->GetStaticMaterials().IsEmpty() || Mesh->GetBounds().SphereRadius<=0) return 0;
    const auto* Body = Mesh->GetBodySetup();
    if (bFragment ? Body->AggGeom.ConvexElems.IsEmpty() : Body->CollisionTraceFlag!=CTF_UseComplexAsSimple) return 0;
    for (const auto& Slot : Mesh->GetStaticMaterials())
        if (!Slot.MaterialInterface || (!Slot.MaterialInterface->GetPathName().StartsWith(TEXT("/Game/Demolition/Landmarks/Materials/")) &&
            !Slot.MaterialInterface->GetPathName().StartsWith(TEXT("/Game/Demolition/Equipment/")))) return 0;
    return Mesh->GetNumTriangles(0);
}

bool UDemolitionEditorLibrary::SetSurface(UDemolitionCatalog* Catalog,FName Code,UMaterialInterface* Surface)
{
    if (!Catalog || Code.IsNone() || !Surface) return false;
    Catalog->Surfaces.Add(Code,Surface);
    return true;
}

bool UDemolitionEditorLibrary::AddPrototype(UDemolitionCatalog* Catalog,FName TypeId,FName Variant,UStaticMesh* Mesh,
    const TArray<UStaticMesh*>& Parts,const TArray<int32>& Weights)
{
    if (!Catalog || !Catalog->Modules.Contains(TypeId) || Variant.IsNone() || !Mesh || Parts.IsEmpty()) return false;
    auto Spec = Catalog->Modules.FindChecked(TypeId);
    Spec.IntactMesh = Mesh;
    Spec.Parts.Reset();
    Spec.Materials.Reset();
    Spec.ZoneWeights = Weights;
    for (auto* Part : Parts)
    {
        if (!Part) return false;
        Spec.Parts.Add(Part);
    }
    for (const auto& Slot : Mesh->GetStaticMaterials()) Spec.Materials.Add(Slot.MaterialInterface.Get());
    if (!CheckPrototype(Spec,Mesh,Parts)) return false;
    if (Variant=="A") Catalog->Modules.Add(TypeId,Spec);
    Catalog->Prototypes.Add(FName(*(TypeId.ToString()+TEXT("_")+Variant.ToString())),Spec);
    return true;
}

bool UDemolitionEditorLibrary::CheckPrototype(const FAssetSpec& Spec,UStaticMesh* Mesh,const TArray<UStaticMesh*>& Parts)
{
    if (!Spec.IsValidSpec() || !Mesh || Spec.IntactMesh.LoadSynchronous()!=Mesh || Spec.Parts.Num()!=Parts.Num() ||
        Spec.Materials.Num()!=Mesh->GetStaticMaterials().Num()) return false;
    for (int32 I=0; I<Parts.Num(); ++I)
        if (!Parts[I] || Spec.Parts[I].LoadSynchronous()!=Parts[I]) return false;
    for (int32 I=0; I<Spec.Materials.Num(); ++I)
        if (!Mesh->GetMaterial(I) || Spec.Materials[I].LoadSynchronous()!=Mesh->GetMaterial(I)) return false;
    return true;
}

