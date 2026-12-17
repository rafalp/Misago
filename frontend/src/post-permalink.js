import * as snackbars from "./snackbars"

document.addEventListener("click", async function (event) {
  const element = event.target.closest("[m-post-permalink]")
  if (!!element) {
    event.preventDefault()

    try {
      await navigator.clipboard.writeText(element.href)
      snackbars.success(pgettext("post permalink copied", "Link copied"))
    } catch (error) {
      console.error(error)
    }
  }
})
