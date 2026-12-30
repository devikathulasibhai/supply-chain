import { useState } from "react";
import type { Period } from "../features/orders/api.ts";
import DeliveryPerformance from "../features/orders/DeliveryPerformance.tsx";
import FulfilmentStages from "../features/orders/FulfilmentStages.tsx";
import OrderVolume from "../features/orders/OrderVolume.tsx";
import DemandTrend from "../features/demand/DemandTrend.tsx";
import ExpectedDemand from "../features/outlook/ExpectedDemand.tsx";
import AtRiskOrdersCard from "../features/risks/AtRiskOrdersCard.tsx";

/** The overview: the sections that summarise the supply chain (spec OV-01, OV-02, OV-03 and OV-13 §6.2). */
export default function OverviewPage() {
  // The period the order-volume section shows; the fulfilment (OV-02 BR5) and delivery (OV-03
  // BR19) sections follow it.
  const [period, setPeriod] = useState<Period | undefined>(undefined);

  return (
    <>
      <OrderVolume onPeriodShown={setPeriod} />
      <FulfilmentStages period={period} />
      <DeliveryPerformance period={period} />
      {/* OV-08: always on the data date; the overview's period does not move it. */}
      <ExpectedDemand />
      {/* OV-07: the period's start only moves the chart's start (intent BR104). */}
      <DemandTrend from={period?.start} />
      {/* OV-13: on the data date, not the period (intent O3). */}
      <AtRiskOrdersCard />
    </>
  );
}
