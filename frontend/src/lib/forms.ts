import type { FieldValues, Path, UseFormSetError } from 'react-hook-form'
import type { ApiError } from './api'

/** Put server errors next to their fields. Returns the message to show above the form, if any. */
export function applyErrors<T extends FieldValues>(
  error: ApiError,
  setError: UseFormSetError<T>,
  fields: readonly Path<T>[],
): string {
  let placed = false
  for (const [name, message] of Object.entries(error.fields)) {
    if ((fields as readonly string[]).includes(name)) {
      setError(name as Path<T>, { message }, { shouldFocus: !placed })
      placed = true
    }
  }
  return placed ? '' : error.message
}
