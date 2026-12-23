import { getInitials } from '../../utils/profileCompletion.js'

const SIZES = {
  sm: 'h-8 w-8 text-xs',
  md: 'h-9 w-9 text-sm',
  lg: 'h-14 w-14 text-lg',
}

export default function Avatar({ name = '', size = 'md', className = '' }) {
  return (
    <div
      aria-label={name ? `${name} avatar` : 'User avatar'}
      className={`inline-flex shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-[#4F46E5] to-[#0D9488] font-heading font-semibold text-white select-none ${SIZES[size]} ${className}`}
    >
      {getInitials(name)}
    </div>
  )
}
