import { Component } from 'react'
import { ErrorMessage } from './ErrorMessage'

const UNEXPECTED = { message: 'Ovaj deo stranice trenutno ne može da se prikaže.' }

/**
 * Samostalna celina stranice sa naslovom. Ako njen sadržaj baci grešku, ostatak
 * stranice i dalje radi. Greške učitavanja celina prikazuje sama (ErrorMessage).
 */
export class PageSection extends Component {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  render() {
    const { title, children, className } = this.props
    return (
      <section className={className}>
        <h2 className="mb-5">{title}</h2>
        {this.state.failed ? (
          <ErrorMessage error={UNEXPECTED} onRetry={() => this.setState({ failed: false })} />
        ) : (
          children
        )}
      </section>
    )
  }
}
