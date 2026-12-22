import htmx from "htmx.org"
import { fullDateTime } from "./formats"

const cache = new Map()

export default function processDynamicAttrs(root) {
  root.querySelectorAll("[mg-attr]").forEach(processElement)
}

function processElement(element) {
  const names = element
    .getAttribute("mg-attrs")
    .split(",")
    .map((name) => name.trim())
    .filter((name) => !!name)
  if (!names.length) {
    return
  }

  const replace = getReplace(element)
  const value = getValue(element, replace)

  if (value) {
    removeDynamicAttrs(element)

    names.forEach(function (name) {
      element.setAttribute(name, value)
    })
  }
}

function getValue(element, replace) {
  const value = (element.getAttribute("mg-attr-value") || "").trim()
  if (!value) {
    return undefined
  }

  if (replace) {
    return replaceValueTokens(value, replace)
  }

  return value
}

function getReplace(element) {
  const raw = element.getAttribute("mg-attr-replace")
  if (!raw) {
    return undefined
  }

  const defEnd = raw.indexOf("=")
  if (defEnd < 1) {
    return undefined
  }

  const def = raw.substring(0, defEnd).trim()
  const value = raw.substring(defEnd + 1).trim()

  if (!def) {
    return undefined
  }

  const nameEnd = def.indexOf(":")
  if (nameEnd !== -1) {
    const name = def.substring(0, nameEnd).trim()
    const filter = def.substring(nameEnd + 1).trim()

    if (!name || !filter) {
      return undefined
    }

    return { name, filter, value }
  }

  const name = def
  if (!name) {
    return undefined
  }

  return { name, value }
}

function replaceValueTokens(value, replace) {
  if (!replace.filter) {
    return value.replace(`%(${replace.name})s`, replace.value)
  }

  return value.replace(
    `%(${replace.name})s`,
    filterReplaceToken(replace.filter, replace.value)
  )
}

function filterReplaceToken(filter, value) {
  if (filter === "fulldatetime") {
    return fullDateTime.format(getParsedDate(value))
  }

  return value
}

function getParsedDate(value) {
  if (!cache.has(value)) {
    cache.set(value, new Date(value))
  }
  return cache.get(value)
}

function removeDynamicAttrs(element) {
  element.removeAttribute("mg-attr")
  element.removeAttribute("mg-attr-value")
  element.removeAttribute("mg-attr-replace")
}

htmx.onLoad(processDynamicAttrs)
