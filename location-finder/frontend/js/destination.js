import { requestDestination } from "./api.js";

// Owns the destination dialog and its asynchronous request lifecycle.
export class DestinationDialog {
    constructor() {
        this.dialog = document.getElementById("destination-dialog");
        this.title = document.getElementById("destination-title");
        this.status = document.getElementById("destination-status");
        this.content = document.getElementById("destination-content");
        this.source = null;
        this.generation = 0;
        this.timer = null;

        this.dialog.addEventListener("close", () => this.cancel());
        window.addEventListener("pagehide", () => {
            this.cancel();
            if (this.dialog.open) this.dialog.close();
        });
    }

    cancel() {
        this.generation += 1;
        this.source?.close();
        this.source = null;
        window.clearTimeout(this.timer);
        this.timer = null;
    }

    async open(candidate) {
        this.cancel();
        const generation = this.generation;
        const active = () => generation === this.generation && this.dialog.open;

        this.title.textContent = candidate.name || "Unnamed location";
        this.content.replaceChildren();
        this.setStatus("Loading tourism statistics…", "loading");
        if (!this.dialog.open) this.dialog.showModal();

        try {
            const response = await requestDestination({
                location_id: String(candidate.id),
                name: candidate.name || "Unnamed location",
                latitude: candidate.coordinates.latitude,
                longitude: candidate.coordinates.longitude,
            });
            if (!active()) return;
            if (!response.request_id) throw new Error("Missing request identifier.");

            const source = new EventSource(
                `/api/destinations/${encodeURIComponent(response.request_id)}/stream`
            );
            this.source = source;
            this.timer = window.setTimeout(() => {
                if (!active()) return;
                this.cancel();
                this.setStatus("Destination analysis timed out. Please try again.", "error");
            }, 75000);

            source.onmessage = event => {
                if (!active()) return;
                this.cancel();
                try {
                    const result = JSON.parse(event.data);
                    if (result.request_id !== response.request_id) {
                        throw new Error("Unexpected request identifier.");
                    }
                    this.showResult(result);
                } catch (error) {
                    this.setStatus(error.message || "Invalid destination result.", "error");
                }
            };

            source.onerror = () => {
                if (!active()) return;
                this.cancel();
                this.setStatus("Connection lost. Close this window and try again.", "error");
            };
        } catch (error) {
            if (active()) {
                this.cancel();
                this.setStatus(error.message, "error");
            }
        }
    }

    setStatus(message, state = "") {
        this.status.textContent = message;
        this.status.dataset.state = state;
        this.status.hidden = !message;
        this.dialog.setAttribute("aria-busy", String(state === "loading"));
    }

    showResult(result) {
        if (result.status !== "success") {
            const messages = {
                not_supported: "Tourism statistics are currently supported only for Slovenia.",
                no_data: "No tourism statistics are available for this municipality.",
                timeout: "Destination analysis timed out. Please try again.",
                error: "Destination analysis failed. Please try again.",
            };
            this.setStatus(messages[result.status] || "Unexpected destination result.",
                result.status === "not_supported" || result.status === "no_data" ? "" : "error");
            return;
        }

        const data = result.tourism_data;
        const monthly = data.monthly_overnights;
        const annual = data.annual_trends;
        const extremes = data.extreme_months;
        const format = value => value == null ? "Not available" : Number(value).toLocaleString("en-GB");
        const element = (tag, className, text) => {
            const node = document.createElement(tag);
            if (className) node.className = className;
            if (text !== undefined) node.textContent = text;
            return node;
        };
        const fragment = document.createDocumentFragment();
        fragment.append(element("h3", "", `${result.municipality.name} · ${data.year}`));

        const summary = element("div", "destination-summary");
        for (const [label, item] of [["Most visited month", extremes?.most_visited], ["Least visited month", extremes?.least_visited]]) {
            const tile = element("div", "destination-tile");
            tile.append(element("span", "destination-muted", label),
                element("strong", "", item?.month || "Not available"),
                element("span", "", item ? `${format(item.overnights)} overnight stays` : ""));
            summary.append(tile);
        }
        fragment.append(summary, element("h3", "", "Monthly overnight stays"));
        const max = Math.max(1, ...monthly.map(item => item.overnights ?? 0));
        const bars = element("div", "destination-bars");
        for (const item of monthly) {
            const row = element("div", "destination-bar-row");
            const track = element("div", "destination-track");
            const bar = element("div", "destination-bar");
            bar.style.width = `${100 * (item.overnights ?? 0) / max}%`;
            track.setAttribute("aria-hidden", "true");
            track.append(bar);
            row.append(element("span", "", item.month_name), track,
                element("span", "destination-value", format(item.overnights)));
            bars.append(row);
        }
        fragment.append(bars, element("h3", "", "Annual tourism trends"));
        const table = element("table", "destination-table");
        const head = table.createTHead().insertRow();
        for (const label of ["Year", "Overnight stays", "Coverage"]) {
            const cell = element("th", "", label);
            cell.scope = "col";
            head.append(cell);
        }
        const body = table.createTBody();
        for (const item of annual) {
            const row = body.insertRow();
            for (const value of [item.year, format(item.total_overnights), `${item.available_months}/12 months${item.complete_year ? "" : " (partial)"}`]) {
                row.insertCell().textContent = value;
            }
        }
        fragment.append(table, element("p", "destination-muted", "Source: SURS. Missing months are not zero. Partial years are not directly comparable with full years. Most/least visited months are based on available data."));
        this.content.replaceChildren(fragment);
        this.setStatus("");
    }
}
