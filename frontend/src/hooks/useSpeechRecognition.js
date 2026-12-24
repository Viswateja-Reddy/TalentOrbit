import { useCallback, useEffect, useRef, useState } from 'react'

/**
 * Reusable browser Web Speech API recognition hook.
 * - Feature-detects SpeechRecognition / webkitSpeechRecognition safely.
 * - Never auto-submits transcripts; caller lets user review & edit first.
 * - Never requests microphone permission until user calls startListening().
 */
export function useSpeechRecognition({ lang = 'en-IN', onFinalTranscript } = {}) {
  const SpeechCtor =
    typeof window !== 'undefined'
      ? window.SpeechRecognition || window.webkitSpeechRecognition
      : null
  const isSupported = Boolean(SpeechCtor)

  const recognitionRef = useRef(null)
  const [isListening, setIsListening] = useState(false)
  const [interimText, setInterimText] = useState('')
  const [error, setError] = useState('')

  const stopListening = useCallback(() => {
    try {
      recognitionRef.current?.stop()
    } catch {
      // ignore stop errors when already inactive
    }
    setIsListening(false)
    setInterimText('')
  }, [])

  const startListening = useCallback(() => {
    if (!SpeechCtor) {
      setError('Speech recognition is not supported in this browser. Please type your answer.')
      return
    }
    setError('')
    try {
      const rec = new SpeechCtor()
      rec.lang = lang
      rec.continuous = true
      rec.interimResults = true

      rec.onresult = (event) => {
        let interim = ''
        let finalText = ''
        for (let i = event.resultIndex; i < event.results.length; i += 1) {
          const chunk = event.results[i][0]?.transcript || ''
          if (event.results[i].isFinal) finalText += `${chunk} `
          else interim += chunk
        }
        setInterimText(interim.trim())
        if (finalText.trim() && onFinalTranscript) {
          onFinalTranscript(finalText.trim())
        }
      }

      rec.onerror = (event) => {
        const code = event?.error || 'unknown'
        if (code === 'not-allowed' || code === 'service-not-allowed') {
          setError('Microphone permission denied. Switch to text input or allow microphone access.')
        } else if (code === 'no-speech') {
          setError('No speech detected. Try speaking again or type your response.')
        } else {
          setError('Voice recognition encountered an error. You can continue typing your answer.')
        }
        setIsListening(false)
        setInterimText('')
      }

      rec.onend = () => {
        setIsListening(false)
        setInterimText('')
      }

      recognitionRef.current = rec
      rec.start()
      setIsListening(true)
    } catch {
      setError('Could not start microphone recognition. Please use text input.')
      setIsListening(false)
    }
  }, [SpeechCtor, lang, onFinalTranscript])

  useEffect(() => () => {
    try {
      recognitionRef.current?.abort()
    } catch {
      // ignore cleanup errors
    }
  }, [])

  return {
    isSupported,
    isListening,
    interimText,
    error,
    startListening,
    stopListening,
    clearError: () => setError(''),
  }
}
