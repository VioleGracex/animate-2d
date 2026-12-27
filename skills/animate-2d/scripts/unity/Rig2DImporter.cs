// Builds a Unity 2D Animation character (bones, Sprite Skins, clips) from NAME.rig2d.json, written by to_unity.py.
// Needs Unity 6 and the package com.unity.2d.animation. Select the json, then Tools > 2D Rig > Import selected.
using System; using System.Collections.Generic; using System.IO; using System.Linq;
using Unity.Collections; using UnityEditor; using UnityEditor.Animations; using UnityEngine; using UnityEngine.Rendering; using UnityEngine.U2D; using UnityEngine.U2D.Animation;
public static class Rig2DImporter
{
    [Serializable] public class Bone { public string name; public int parent; public float[] at; public float length; }
    [Serializable] public class Picture { public string slot, name, image; public int order; public bool shown; public float[] color, vertices, uvs, binds, weight; public int[] triangles, bones, index; }
    [Serializable] public class Track { public int bone, what; public float[] time, value; }
    [Serializable] public class Switch { public int picture; public float[] time; public int[] on; }
    [Serializable] public class Tint { public int picture; public float[] time, rgba; }
    [Serializable] public class Clip { public string name; public float length; public bool loop; public Track[] tracks; public Switch[] switches; public Tint[] colors; }
    [Serializable] public class Rig { public string name; public float unitsPerPixel; public Bone[] bones; public Picture[] pictures; public Clip[] clips; }

    [MenuItem("Tools/2D Rig/Import selected")]
    static void ImportSelected()
    {
        foreach (var o in Selection.objects) { var p = AssetDatabase.GetAssetPath(o); if (p.EndsWith(".rig2d.json")) Selection.activeObject = Import(p); }
    }

    public static GameObject Import(string json)
    {
        var rig = JsonUtility.FromJson<Rig>(File.ReadAllText(json)); var dir = Path.GetDirectoryName(json).Replace('\\', '/'); var u = rig.unitsPerPixel;
        var tex = new Dictionary<string, Texture2D>();
        foreach (var im in rig.pictures.Select(p => p.image).Distinct())
        {
            var path = $"{dir}/images/{im}.png"; var ti = (TextureImporter)AssetImporter.GetAtPath(path);
            ti.textureType = TextureImporterType.Sprite; ti.spriteImportMode = SpriteImportMode.Single; ti.alphaIsTransparency = true; ti.mipmapEnabled = false; ti.npotScale = TextureImporterNPOTScale.None; ti.maxTextureSize = 8192; ti.textureCompression = TextureImporterCompression.CompressedHQ;
            ti.SaveAndReimport(); tex[im] = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        var root = new GameObject(rig.name); root.AddComponent<SortingGroup>();
        var T = new Transform[rig.bones.Length]; var where = new string[rig.bones.Length];
        for (int i = 0; i < T.Length; i++)
        {
            var b = rig.bones[i]; T[i] = new GameObject(b.name).transform; T[i].SetParent(b.parent < 0 ? root.transform : T[b.parent], false); where[i] = (b.parent < 0 ? "" : where[b.parent] + "/") + b.name;
            T[i].localPosition = new Vector3(b.at[0] * u, b.at[1] * u, 0); T[i].localEulerAngles = new Vector3(0, 0, b.at[2]); T[i].localScale = new Vector3(b.at[3], b.at[4], 1);
        }

        var store = $"{dir}/{rig.name}_sprites.asset"; AssetDatabase.DeleteAsset(store); var paths = new string[rig.pictures.Length];
        var folder = new GameObject("Pictures").transform; folder.SetParent(root.transform, false);
        for (int i = 0; i < rig.pictures.Length; i++)
        {
            var p = rig.pictures[i]; var s = Make(p, rig, tex[p.image], u); s.name = $"{p.slot}__{p.name}".Replace('/', '_');
            if (i == 0) AssetDatabase.CreateAsset(s, store); else AssetDatabase.AddObjectToAsset(s, store);
            var g = new GameObject(s.name); g.transform.SetParent(folder, false); paths[i] = "Pictures/" + g.name;
            var r = g.AddComponent<SpriteRenderer>(); r.sprite = s; r.sortingOrder = p.order; r.color = new Color(p.color[0], p.color[1], p.color[2], p.color[3]); r.enabled = p.shown;
            var k = g.AddComponent<SpriteSkin>(); SetRoot(k, T[0]); k.SetBoneTransforms(p.bones.Select(b => T[b]).ToArray()); k.alwaysUpdate = true;
        }
        AssetDatabase.SaveAssets();

        var ctrl = $"{dir}/{rig.name}.controller"; AssetDatabase.DeleteAsset(ctrl); var ac = AnimatorController.CreateAnimatorControllerAtPath(ctrl);
        foreach (var c in rig.clips)
        {
            var a = new AnimationClip { frameRate = 60 }; var set = AnimationUtility.GetAnimationClipSettings(a); set.loopTime = c.loop; set.stopTime = c.length; AnimationUtility.SetAnimationClipSettings(a, set);
            foreach (var bone in c.tracks.GroupBy(t => t.bone)) Bones(a, where[bone.Key], rig.bones[bone.Key], bone.ToArray(), c.length, u);
            foreach (var w in c.switches) AnimationUtility.SetEditorCurve(a, AnimationUtility.GetAnimatableBindings(root.transform.Find(paths[w.picture]).gameObject, root).First(b => b.type == typeof(SpriteRenderer) && b.propertyName == "m_Enabled"), Curve(w.time, w.on.Select(x => (float)x).ToArray(), true));
            foreach (var w in c.colors) for (int q = 0; q < 4; q++) AnimationUtility.SetEditorCurve(a, EditorCurveBinding.FloatCurve(paths[w.picture], typeof(SpriteRenderer), "m_Color." + "rgba"[q]), Curve(w.time, w.time.Select((_, i) => w.rgba[4 * i + q]).ToArray(), false));
            var file = $"{dir}/{rig.name}_{c.name}.anim"; AssetDatabase.DeleteAsset(file); AssetDatabase.CreateAsset(a, file); ac.AddMotion(a);
        }
        root.AddComponent<Animator>().runtimeAnimatorController = ac;
        var prefab = PrefabUtility.SaveAsPrefabAsset(root, $"{dir}/{rig.name}.prefab"); UnityEngine.Object.DestroyImmediate(root); AssetDatabase.SaveAssets();
        Debug.Log($"{rig.name}: {rig.bones.Length} bones, {rig.pictures.Length} pictures, {rig.clips.Length} clips"); return prefab;
    }

    static void SetRoot(SpriteSkin k, Transform t)      // SetRootTransform in 2D Animation 17, SetRootBone before
    {
        var m = typeof(SpriteSkin).GetMethod("SetRootTransform") ?? typeof(SpriteSkin).GetMethod("SetRootBone"); m.Invoke(k, new object[] { t });
    }

    static void Bones(AnimationClip a, string path, Bone b, Track[] tracks, float length, float u)
    {
        // Unity wants x, y and z of a property together, so a moved axis brings its still neighbours along
        void Put(string property, float[] still, int[] what, float scale)
        {
            if (!tracks.Any(t => what.Contains(t.what))) return;
            for (int q = 0; q < 3; q++) { var t = what[q] < 0 ? null : tracks.FirstOrDefault(z => z.what == what[q]); AnimationUtility.SetEditorCurve(a, EditorCurveBinding.FloatCurve(path, typeof(Transform), property + "." + "xyz"[q]), t == null ? Curve(new[] { 0f, length }, new[] { still[q] * scale, still[q] * scale }, false) : Curve(t.time.Length == 1 ? new[] { 0f, length } : t.time, (t.time.Length == 1 ? new[] { t.value[0], t.value[0] } : t.value).Select(v => v * scale).ToArray(), false)); }
        }
        Put("m_LocalPosition", new[] { b.at[0], b.at[1], 0 }, new[] { 0, 1, -1 }, u); Put("localEulerAnglesRaw", new[] { 0, 0, b.at[2] }, new[] { -1, -1, 2 }, 1); Put("m_LocalScale", new[] { b.at[3], b.at[4], 1 }, new[] { 3, 4, -1 }, 1);
    }

    static AnimationCurve Curve(float[] t, float[] v, bool step)
    {
        var c = new AnimationCurve(); for (int i = 0; i < t.Length; i++) c.AddKey(new Keyframe(t[i], v[i]));
        for (int i = 0; i < c.length; i++) { var m = step ? AnimationUtility.TangentMode.Constant : AnimationUtility.TangentMode.Linear; AnimationUtility.SetKeyLeftTangentMode(c, i, m); AnimationUtility.SetKeyRightTangentMode(c, i, m); }
        return c;
    }

    static Sprite Make(Picture p, Rig rig, Texture2D tex, float u)
    {
        var s = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(.5f, .5f), 1 / u, 0, SpriteMeshType.FullRect); int n = p.vertices.Length / 2;
        s.SetVertexCount(n);
        using (var v = new NativeArray<Vector3>(Enumerable.Range(0, n).Select(i => new Vector3(p.vertices[2 * i] * u, p.vertices[2 * i + 1] * u, 0)).ToArray(), Allocator.Temp)) s.SetVertexAttribute(VertexAttribute.Position, v);
        using (var v = new NativeArray<Vector2>(Enumerable.Range(0, n).Select(i => new Vector2(p.uvs[2 * i], p.uvs[2 * i + 1])).ToArray(), Allocator.Temp)) s.SetVertexAttribute(VertexAttribute.TexCoord0, v);
        using (var v = new NativeArray<BoneWeight>(Enumerable.Range(0, n).Select(i => new BoneWeight { boneIndex0 = p.index[4 * i], boneIndex1 = p.index[4 * i + 1], boneIndex2 = p.index[4 * i + 2], boneIndex3 = p.index[4 * i + 3], weight0 = p.weight[4 * i], weight1 = p.weight[4 * i + 1], weight2 = p.weight[4 * i + 2], weight3 = p.weight[4 * i + 3] }).ToArray(), Allocator.Temp)) s.SetVertexAttribute(VertexAttribute.BlendWeight, v);
        using (var v = new NativeArray<ushort>(p.triangles.Select(i => (ushort)i).ToArray(), Allocator.Temp)) s.SetIndices(v);
        using (var v = new NativeArray<Matrix4x4>(p.bones.Select((_, k) => { var m = Matrix4x4.identity; m.m00 = p.binds[6 * k]; m.m01 = p.binds[6 * k + 1]; m.m03 = p.binds[6 * k + 2] * u; m.m10 = p.binds[6 * k + 3]; m.m11 = p.binds[6 * k + 4]; m.m13 = p.binds[6 * k + 5] * u; return m; }).ToArray(), Allocator.Temp)) s.SetBindPoses(v);
        s.SetBones(p.bones.Select((b, k) => { var m = Matrix4x4.identity; m.m00 = p.binds[6 * k]; m.m01 = p.binds[6 * k + 1]; m.m03 = p.binds[6 * k + 2] * u; m.m10 = p.binds[6 * k + 3]; m.m11 = p.binds[6 * k + 4]; m.m13 = p.binds[6 * k + 5] * u; m = m.inverse; return new SpriteBone { name = rig.bones[b].name, parentId = -1, length = rig.bones[b].length * u, position = m.GetColumn(3), rotation = Quaternion.Euler(0, 0, Mathf.Atan2(m.m10, m.m00) * Mathf.Rad2Deg) }; }).ToArray());
        return s;
    }
}
