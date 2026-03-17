import type { GenerateResult } from "../api/client";

interface Props {
  result: GenerateResult;
}

export default function InsightsPanel({ result }: Props) {
  const { insights } = result;
  const summary = insights.campaign_summary;

  return (
    <div className="insights">
      <div className="insights__section">
        <h3>Campaign Summary</h3>
        <dl className="insights__dl">
          {Object.entries(summary).map(([key, value]) => (
            <div key={key} className="insights__row">
              <dt>{key.replace(/_/g, " ")}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
      </div>

      <div className="insights__section">
        <h3>Executive Summary</h3>
        <ul className="insights__list">
          {insights.executive_summary.map((point, i) => (
            <li key={i}>{point}</li>
          ))}
        </ul>
      </div>

      <div className="insights__section">
        <h3>Supporting Insights</h3>
        {insights.supporting_insights.map((si, i) => (
          <div key={i} className="insights__card">
            <p className="insights__takeaway">{si.takeaway}</p>
            <p className="insights__implication">{si.insight_and_brand_implication}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
