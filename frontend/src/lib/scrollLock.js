// Locks page scrolling while one or more modals are open.
// (Needed now that the document scrolls instead of an inner container — otherwise
// the page scrolls behind fixed modals and the flatpickr calendar drifts away.)
let openCount = 0

export function lockScroll(){
  openCount += 1
  if(openCount === 1) document.documentElement.style.overflow = 'hidden'
}

export function unlockScroll(){
  openCount = Math.max(0, openCount - 1)
  if(openCount === 0) document.documentElement.style.overflow = ''
}
