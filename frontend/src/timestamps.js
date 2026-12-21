import htmx from "htmx.org"

import {
  dateRelative,
  dateRelativeInSentence,
  dateRelativeShort,
  fullDateTime,
} from "./formats"

const cache = new Map()

export function updateTimestamps(target) {
  const root = target || document
  root
    .querySelectorAll("[mg-timestamp],[misago-timestamp]")
    .forEach(updateTimestamp)
}

export function updateTimestamp(element) {
  const timestamp =
    element.getAttribute("mg-timestamp") ||
    element.getAttribute("misago-timestamp")
  const format =
    element.getAttribute("mg-timestamp-format") ||
    element.getAttribute("misago-timestamp-format")

  if (!cache.has(timestamp)) {
    cache.set(timestamp, new Date(timestamp))
  }

  const date = cache.get(timestamp)

  if (format !== "full" && !element.hasAttribute("mg-timestamp-title")) {
    element.setAttribute("mg-timestamp-title", "true")
    element.setAttribute("title", fullDateTime.format(date))
  }

  if (format === "short") {
    element.textContent = dateRelativeShort(date)
  } else if (format === "full") {
    element.textContent = fullDateTime.format(date)
  } else if (format === "sentence") {
    element.textContent = dateRelativeInSentence(date)
  } else {
    element.textContent = dateRelative(date)
  }
}

export function startTimestampsUpdates() {
  document
    .querySelectorAll("[mg-timestamp],[misago-timestamp]")
    .forEach(updateTimestamp)

  updateTimestamps()
  window.setInterval(updateTimestamps, 1000 * 55)
}

htmx.onLoad(updateTimestamps)
