import { Suspense, lazy } from "react";

const PlotlyChart = lazy(() => import("react-plotly.js"));

export default function LazyPlot(props) {
  const height = props.layout?.height ?? 260;
  return (
    <Suspense
      fallback={
        <div className="plot-loading" style={{ minHeight: `${height}px` }}>
          <span>Loading chart…</span>
        </div>
      }
    >
      <PlotlyChart {...props} />
    </Suspense>
  );
}
