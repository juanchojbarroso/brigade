import Image from "next/image";
import QRCode from "qrcode";
import type { JSX } from "react";

import { WORKER_APP_EXPO_GO_URL, WORKER_APP_WEB_URL } from "@/lib/config";

const QR_SIZE_PX = 160;

// Built on the server as SVG: no client JavaScript, no request to a QR service when the page renders.
async function toQrDataUri(text: string): Promise<string> {
  const svg = await QRCode.toString(text, { type: "svg", margin: 2, errorCorrectionLevel: "M" });
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
}

export async function WorkerApp(): Promise<JSX.Element> {
  const [webQr, expoGoQr] = await Promise.all([
    toQrDataUri(WORKER_APP_WEB_URL),
    toQrDataUri(WORKER_APP_EXPO_GO_URL),
  ]);
  const webHost = new URL(WORKER_APP_WEB_URL).host;

  return (
    <>
      <p>
        Staff set their availability and see their shifts in the worker app. Try it as one of the demo
        workers.
      </p>
      <div className="mt-4 flex flex-wrap gap-6">
        <figure>
          <Image
            src={webQr}
            alt="QR code that opens the worker app in a phone's browser"
            width={QR_SIZE_PX}
            height={QR_SIZE_PX}
            unoptimized
            className="border-border border-2"
          />
          <figcaption className="mt-2">
            <span className="label block">In a browser</span>
            <a href={WORKER_APP_WEB_URL} className="text-link underline">
              {webHost}
            </a>
          </figcaption>
        </figure>
        <figure>
          <Image
            src={expoGoQr}
            alt="QR code that opens the worker app in Expo Go"
            width={QR_SIZE_PX}
            height={QR_SIZE_PX}
            unoptimized
            className="border-border border-2"
          />
          <figcaption className="mt-2">
            <span className="label block">Native, in Expo Go</span>
            Latest published version
          </figcaption>
        </figure>
      </div>
    </>
  );
}
