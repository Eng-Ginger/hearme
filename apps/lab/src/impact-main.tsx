// HearMe Impact Calculator page (/impact.html). No 3D: only React.
import { createRoot } from "react-dom/client";
import { ImpactPage } from "./impact/ImpactPage";
import "./impact/impact.css";
createRoot(document.getElementById("root")!).render(<ImpactPage />);
