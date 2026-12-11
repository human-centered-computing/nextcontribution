# NextContribution · Kanıta dayalı katkı kaydı ve düzeltme

[English](WORKFLOW.md) · [Türkçe](WORKFLOW.tr.md) · [Modül sayfası](../README.tr.md)

Belgelenmiş çalışan yerel aday. İnsan ve yapay zekâ destekli emeği bağımsız incelemeyle kaydeder; canlı ortam ve bağımsız kriptografik kanıt doğrulaması iddia edilmez.

![İş akışı ve durma koşulu](../assets/workflow.tr.svg)

## Algoritma

1. **Emeği ve sürümünü kaydet.** Projeyi, işi ve tam kanıt referansını bağla. Özgün yazarları, bakımcıları, inceleyenleri ve yapay zekâ destekli katkıları ayır.
2. **Emek, çıktı ve etkiyi ayır.** Yükleyen hesabı, commit sayısı veya incelenmemiş ölçümle kredi verme. Kanıt türleri ile belirsizlikleri ayrı tut.
3. **Atfı bağımsız incelet.** Yetkili bağımsız inceleyen katkıyı doğrular, düzeltmeye geri verir veya itirazı işaretler. Kayıt gönderen servis hesabı onay vermez.
4. **İtirazı veya düzeltmeyi ekle.** Katkıcı kaydı inceleyebilsin ve itiraz edebilsin. İncelenen düzeltmeyi yeni olay olarak ekle; eski kaydı koru.
5. **Yalnız onaylı özeti yayımla.** Yalnız paylaşımı onaylanan bilgileri özetle. İsteğe bağlı bütünlük kaydı yazarlık veya fayda kanıtı değildir, kişi puanı içermez.

## Durma koşulları

İncelenmemiş beyan doğrulanmış katkı sayılmaz. Özel kayıt, kişisel veri veya puan otomatik yayımlanmaz.

## Önerilen kabul kontrolleri

- Yükleyen hesap ile yazar birbirinden ayrı tutulmalı.
- Kayıt gönderen hesap katkı beyanını onaylayamamalı.
- Düzeltme önceki kaydı silmeden ona bağlanmalı.

Bu dokümantasyon değişikliği yeni bir çalışma zamanı testi veya dağıtım kanıtı değildir.

## Kaynak ve kapsam

- İncelenen `main` commit’i: `deaa915573ce5a8c6efbeec4d89749f7796b3a80`.
- [ARCHITECTURE.md](ARCHITECTURE.md)
- [RELEASE-0.2.0-rc.1.md](RELEASE-0.2.0-rc.1.md)
