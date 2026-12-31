import { useState } from "react";
import { threeMonthsEndingOn, type Period } from "../features/orders/api.ts";
import DeliveryPerformance from "../features/orders/DeliveryPerformance.tsx";
import FulfilmentStages from "../features/orders/FulfilmentStages.tsx";
import OrderVolume from "../features/orders/OrderVolume.tsx";
import OrdersPeriodFilter from "../features/orders/OrdersPeriodFilter.tsx";
import ExpectedDemand from "../features/outlook/ExpectedDemand.tsx";
import AtRiskOrdersCard from "../features/risks/AtRiskOrdersCard.tsx";

/** The overview: the sections that summarise the supply chain (spec OV-01, OV-02, OV-03 and OV-13 §6.2). */
export default function OverviewPage() {
  // One period filter for the three order sections. `requested` is what the filter asked for
  // (undefined: the default, the 3 months up to the latest order date); `period` is what the
  // order-volume section shows, and the fulfilment (OV-02 BR5) and delivery (OV-03 BR19)
  // sections follow it.
  const [requested, setRequested] = useState<Period | undefined>(undefined);
  const [period, setPeriod] = useState<Period | undefined>(undefined);
  // The latest order date in the data: the quick ranges end on it.
  const [latestOrderDate, setLatestOrderDate] = useState<string | undefined>(undefined);
  const [rejected, setRejected] = useState(false);
  // The sections that follow the period wait for it, so they never first show another range;
  // if the order volumes cannot be loaded, they load the server's default period as before.
  const [volumeFailed, setVolumeFailed] = useState(false);
  const followersReady = period !== undefined || volumeFailed;

  return (
    <>
      <OrdersPeriodFilter
        period={period}
        latestOrderDate={latestOrderDate}
        rejected={rejected}
        onChange={(next) => {
          setRejected(false);
          setRequested(next);
        }}
      />
      <OrderVolume
        periodFields={false}
        period={requested}
        onPeriodShown={(shown, latest) => {
          setPeriod(shown);
          setLatestOrderDate(latest);
        }}
        onPeriodRejected={() => setRejected(true)}
        defaultPeriod={threeMonthsEndingOn}
        onUnavailable={() => setVolumeFailed(true)}
      />
      {followersReady && <FulfilmentStages period={period} />}
      {followersReady && <DeliveryPerformance period={period} />}
      {/* OV-13: directly under Delivery performance; on the data date, not the period (intent O3). */}
      <AtRiskOrdersCard />
      {/* Expected demand (OV-07 and OV-08 merged): on the data date, with its own filters;
          the overview's period does not move it. */}
      <ExpectedDemand />
    </>
  );
}
