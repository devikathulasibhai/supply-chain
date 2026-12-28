import { useState } from "react";
import type { Period } from "../features/orders/api.ts";
import FulfilmentStages from "../features/orders/FulfilmentStages.tsx";
import OrderVolume from "../features/orders/OrderVolume.tsx";

/** The overview: the sections that summarise the supply chain (spec OV-01 §6.2, OV-02 §6.2). */
export default function OverviewPage() {
  // The period the order-volume section shows; the fulfilment section follows it (OV-02 BR5).
  const [period, setPeriod] = useState<Period | undefined>(undefined);

  return (
    <>
      <OrderVolume onPeriodShown={setPeriod} />
      <FulfilmentStages period={period} />
    </>
  );
}
