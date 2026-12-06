using UnityEngine;

namespace SlugcatCreator
{
    internal static class WingArtwork
    {
        private static readonly Vector2[][] Outlines = {
            Points(4,24, 13,33, 25,37, 42,34, 57,27, 45,22, 32,14, 18,15, 9,19),
            Points(4,24, 17,34, 33,41, 46,42, 59,36, 48,27, 55,25, 43,19,
                47,16, 33,13, 35,10, 23,10, 18,13, 10,16),
            Points(4,24, 17,34, 25,43, 35,42, 58,37, 47,30, 43,21, 43,15,
                32,20, 25,18, 22,12, 14,17, 7,17),
            Points(4,24, 18,33, 33,38, 47,37, 59,31, 57,27, 39,24, 51,17,
                50,12, 39,11, 24,14, 14,19),
            Points(4,24, 17,38, 31,44, 44,41, 54,32, 54,26, 49,21, 50,15,
                44,9, 33,8, 24,11, 16,18),
        };

        private static readonly Color[] Colors = {
            new Color(.56f, .78f, .36f), new Color(.91f, .84f, .68f),
            new Color(.70f, .61f, .77f), new Color(.56f, .84f, .90f),
            new Color(.91f, .72f, .81f),
        };

        internal static Texture2D Make(int shape, int layer, bool untinted = false)
        {
            const int width = 64, height = 48;
            var texture = new Texture2D(width, height, TextureFormat.RGBA32, false);
            texture.wrapMode = TextureWrapMode.Clamp;
            texture.filterMode = FilterMode.Bilinear;
            var pixels = new Color[width * height];
            Vector2[] outline = Outlines[shape];
            Color baseColor = untinted ? Color.white : Colors[shape];
            for (int y = 1; y < height - 1; y++)
                for (int x = 1; x < width - 1; x++)
                {
                    if (!Inside(outline, x, y))
                        continue;
                    float seam = 24f + x * .06f;
                    if (layer == 0 ? y > seam + 1f : layer == 1 ? y < seam - 1f : Mathf.Abs(y - seam) > 1f)
                        continue;
                    bool rim = !Inside(outline, x - 1, y) || !Inside(outline, x + 1, y)
                        || !Inside(outline, x, y - 1) || !Inside(outline, x, y + 1);
                    float shade = rim ? .5f : Mathf.Lerp(.65f, 1.15f, y / 40f);
                    if (!rim && Detail(shape, x, y))
                        shade = Mathf.Min(1.3f, shade + .25f);
                    shade *= layer == 0 ? .83f : layer == 2 ? 1.18f : 1f;
                    pixels[y * width + x] = new Color(baseColor.r * shade, baseColor.g * shade,
                        baseColor.b * shade, shape == 3 && !rim ? .81f : 1f);
                }
            texture.SetPixels(pixels);
            texture.Apply();
            return texture;
        }

        private static bool Detail(int shape, int x, int y)
        {
            switch (shape)
            {
                case 0: return Mathf.Abs(y - 24f - x * .06f) < 1f
                    || (x > 12 && x < 42 && Mathf.Abs(y - 25f) > 2f && (x + Mathf.Abs(y - 25)) % 10 == 0);
                case 1: return (x + y * 2) % 12 < 2;
                case 2: return Mathf.Abs(y - 24f - (x - 5) * .32f) < 1f
                    || Mathf.Abs(y - 24f + (x - 5) * .22f) < 1f;
                case 3: return Mathf.Abs(y - 24f - x * .12f) < 1f || (x + y) % 12 == 0;
                default: return (x - 36) * (x - 36) + (y - 30) * (y - 30) < 28
                    || (x - 32) * (x - 32) + (y - 16) * (y - 16) < 12;
            }
        }

        private static bool Inside(Vector2[] outline, float x, float y)
        {
            bool inside = false;
            for (int i = 0, j = outline.Length - 1; i < outline.Length; j = i++)
            {
                Vector2 a = outline[i], b = outline[j];
                if ((a.y > y) != (b.y > y) && x < (b.x - a.x) * (y - a.y) / (b.y - a.y) + a.x)
                    inside = !inside;
            }
            return inside;
        }

        private static Vector2[] Points(params int[] coordinates)
        {
            var result = new Vector2[coordinates.Length / 2];
            for (int i = 0; i < result.Length; i++)
                result[i] = new Vector2(coordinates[i * 2], coordinates[i * 2 + 1]);
            return result;
        }
    }
}
