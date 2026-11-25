// SPDX-FileCopyrightText: 2026 ProtonCats and contributors
// SPDX-License-Identifier: MIT
using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.Json;
using System.Windows;
using System.Windows.Media;

namespace Probes
{
    /// <summary>
    /// P12: which font file WPF (through DirectWrite) and which face GDI use for a family name. Each argument is a family;
    /// without arguments the names a Windows interface asks for, plus one that does not exist. Passes when "Segoe UI" does
    /// not come from the file of "Times New Roman". Opens no window.
    /// </summary>
    public static class P12FontFamilies
    {
        const string Name = "p12-font-families";
        static readonly string[] Usual = { "Segoe UI", "Segoe UI Semibold", "Tahoma", "Arial", "Georgia", "Times New Roman", "Verdana", "No Such Family" };
        static readonly int[] Weights = { 400, 600, 700 };

        [STAThread]
        static int Main(string[] args)
        {
            int code = 1;
            try
            {
                Probe.Begin(Name);
                var families = new List<Dictionary<string, object>>();
                foreach (string family in args.Length > 0 ? args : Usual)
                    families.Add(new Dictionary<string, object> { ["family"] = family, ["wpf"] = Faces(family), ["gdi"] = GdiFace(family) });
                Probe.Result["families"] = families;
                Probe.Result["messageFont"] = SystemFonts.MessageFontFamily.Source;
                string sans = FileOf("Segoe UI", 400), serif = FileOf("Times New Roman", 400);
                Probe.Result["segoe"] = sans;
                Probe.Result["times"] = serif;
                if (sans != null && sans != serif) code = 0;
            }
            catch (Exception error)
            {
                Probe.Result["error"] = error.ToString();
            }
            finally
            {
                Probe.Result["exitCode"] = code;
                Probe.Result["pass"] = code == 0;
                Probe.Write(Name);
                Console.WriteLine(JsonSerializer.Serialize(Probe.Result));
            }
            return code;
        }

        static GlyphTypeface Glyphs(string family, int weight)
        {
            var typeface = new Typeface(new FontFamily(family), FontStyles.Normal, FontWeight.FromOpenTypeWeight(weight), FontStretches.Normal);
            return typeface.TryGetGlyphTypeface(out GlyphTypeface glyphs) ? glyphs : null;
        }

        static string FileOf(string family, int weight)
        {
            GlyphTypeface glyphs = Glyphs(family, weight);
            return glyphs == null ? null : Path.GetFileName(glyphs.FontUri.LocalPath).ToLowerInvariant();
        }

        static List<string> Faces(string family)
        {
            var faces = new List<string>();
            foreach (int weight in Weights)
            {
                GlyphTypeface glyphs = Glyphs(family, weight);
                faces.Add(glyphs == null ? $"{weight}: none" : $"{weight}: {FileOf(family, weight)}, weight {glyphs.Weight.ToOpenTypeWeight()}, simulated {glyphs.StyleSimulations}");
            }
            return faces;
        }

        static string GdiFace(string family)
        {
            IntPtr dc = CreateCompatibleDC(IntPtr.Zero), font = CreateFontW(-16, 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 0, 0, family);
            try
            {
                SelectObject(dc, font);
                var face = new StringBuilder(64);
                return GetTextFaceW(dc, face.Capacity, face) > 0 ? face.ToString() : null;
            }
            finally
            {
                DeleteDC(dc);
                DeleteObject(font);
            }
        }

        [DllImport("gdi32.dll")] static extern IntPtr CreateCompatibleDC(IntPtr dc);
        [DllImport("gdi32.dll")] static extern bool DeleteDC(IntPtr dc);
        [DllImport("gdi32.dll")] static extern bool DeleteObject(IntPtr item);
        [DllImport("gdi32.dll")] static extern IntPtr SelectObject(IntPtr dc, IntPtr item);
        [DllImport("gdi32.dll", CharSet = CharSet.Unicode)] static extern int GetTextFaceW(IntPtr dc, int count, StringBuilder name);
        [DllImport("gdi32.dll", CharSet = CharSet.Unicode)]
        static extern IntPtr CreateFontW(int height, int width, int escapement, int orientation, int weight, uint italic, uint underline, uint strike,
                                         uint charset, uint output, uint clip, uint quality, uint pitch, string face);
    }
}
