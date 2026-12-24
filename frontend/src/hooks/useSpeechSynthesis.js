import { useCallback, useEffect, useState } from 'react'

/**
 * Reusable browser SpeechSynthesis hook with safe cleanup on unmount / navigation.
 */
export function useSpeechSynthesis() {
  const synth = typeof window !== 'undefined' && 'speechSynthesis' in window
    ? window.speechSynthesis
    : null
  const isSupported = Boolean(synth)
  const [isSpeaking, setIsSpeaking] = useState(false)
  const [muted, setMuted] = useState(false)

  const cancel = useCallback(() => {
    if (!synth) return
    try {
      synth.cancel()
    } catch {
      // ignore
    }
    setIsSpeaking(false)
  }, [synth])

  const speak = useCallback((text, { rate = 1.0, volume = 1.0 } = {}) => {
    if (!synth || muted || !text) return
    try {
      synth.cancel()
      const cleanText = String(text).replace(/[`*_#>-]+/g, ' ').trim()
      const utter = new window.SpeechSynthesisUtterance(cleanText)
      utter.rate = rate
      utter.volume = volume
      utter.onstart = () => setIsSpeaking(true)
      utter.onend = () => setIsSpeaking(false)
      utter.onerror = () => setIsSpeaking(false)
      synth.speak(utter)
    } catch {
      setIsSpeaking(false)
    }
  }, [synth, muted])

  useEffect(() => () => cancel(), [cancel])

  return { isSupported, isSpeaking, muted, setMuted, speak, cancel }
}
