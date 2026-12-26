// MS5837-30BA basınç algılayıcısının emülatör modeli. Kart gerçek I2C hattından konuşur; derinliği dışarıdan veririz.
using Antmicro.Renode.Core;
using Antmicro.Renode.Peripherals.I2C;
using Antmicro.Renode.Peripherals.UART;

namespace Antmicro.Renode.Peripherals.Sensors
{
    public class MS5837 : II2CPeripheral
    {
        public MS5837(IMachine machine) { Reset(); }

        public decimal Paskal { get; set; } = 101325;      // mutlak basınç

        public void Reset() { sonuc = 0; cevap = new byte[0]; yer = 0; }

        public void Write(byte[] veri)
        {
            foreach (var k in veri)
            {
                yer = 0;
                if (k >= 0xA0 && k <= 0xAE) { var c = Kat[(k - 0xA0) / 2]; cevap = new[] { (byte)(c >> 8), (byte)c }; }
                else if (k >= 0x40 && k <= 0x4A) { sonuc = Ham(); }
                else if (k >= 0x50 && k <= 0x5A) { sonuc = Sicaklik; }
                else if (k == 0x00) { cevap = new[] { (byte)(sonuc >> 16), (byte)(sonuc >> 8), (byte)sonuc }; sonuc = 0; }
            }
        }

        public byte[] Read(int adet = 1)
        {
            var c = new byte[adet];
            for (var i = 0; i < adet; i++) c[i] = yer < cevap.Length ? cevap[yer++] : (byte)0;
            return c;
        }

        public void FinishTransmission() { }

        private uint Ham()                                  // istenen basıncı verecek ham sayı (formülün tersi)
        {
            double dt = Sicaklik - Kat[5] * 256.0, t = 2000 + dt * Kat[6] / 8388608, f = t < 2000 ? (t - 2000) * (t - 2000) : 0;
            double duyar = Kat[1] * 32768.0 + Kat[3] * dt / 256 - 5 * f / 8, sifir = Kat[2] * 65536.0 + Kat[4] * dt / 128 - 3 * f / 2;
            return (uint)(((double)Paskal / 10 * 8192 + sifir) * 2097152 / duyar);
        }

        private const uint Sicaklik = 6815414;
        private static readonly ushort[] Kat = { 0x2000, 34982, 36352, 20328, 22354, 26646, 26146, 0 };
        private uint sonuc;
        private byte[] cevap;
        private int yer;
    }

    // Kartın kablolarını dışarıdan tutan yardımcı: seri hatta bir satırı tek komutla verir, altı motor darbesini tek komutla okur.
    public class Kablolar : II2CPeripheral
    {
        public Kablolar(IMachine machine) { makine = machine; }

        public void Yolla(string hat, string onaltilik)
        {
            var uart = (IUART)makine["sysbus." + hat];
            for (var i = 0; i < onaltilik.Length; i += 2) uart.WriteChar(System.Convert.ToByte(onaltilik.Substring(i, 2), 16));
        }

        public string Darbeler()
        {
            var s = "";
            foreach (var a in new ulong[] { 0x40010034, 0x40010038, 0x4001003C, 0x40010040, 0x4000043C, 0x40000440 }) s += makine.SystemBus.ReadDoubleWord(a) + ";";
            return "DARBE:" + s;
        }

        public void Reset() { }
        public void Write(byte[] veri) { }
        public byte[] Read(int adet = 1) { return new byte[adet]; }
        public void FinishTransmission() { }

        private readonly IMachine makine;
    }
}
