"""Protocol interfaces for VIA-C PIR reference specification.

This module defines structural (Protocol-based) interfaces that any
implementation can satisfy via duck typing. Protocols grow phase-by-phase:
Phase 1 adds RingElement, Phase 8 adds PIR protocol interfaces.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, Self, runtime_checkable

if TYPE_CHECKING:
    from pir.primitives.params import PIRParams
    from pir.primitives.sampling import DeterministicSampler


@runtime_checkable
class RingElement(Protocol):
    """Protocol for elements of polynomial ring R_{n,q} = Z_q[X]/(X^n + 1).

    Implements: Section 2.2, RLWE ring definition.

    Ring elements support full arithmetic: add, subtract, multiply
    (negacyclic), scalar multiply, negate, and compare for equality.
    Arithmetic between elements with different (n, q) is undefined;
    implementations SHOULD raise ValueError.

    The ring R_{n,q} = Z_q[X]/(X^n + 1) consists of polynomials of degree
    less than n with coefficients in Z_q, where multiplication is reduced
    modulo the cyclotomic polynomial X^n + 1 (negacyclic: X^n = -1).
    """

    @property
    def degree(self) -> int:
        """Ring degree n (number of coefficients)."""
        ...

    @property
    def modulus(self) -> int:
        """Ring modulus q (coefficients live in Z_q)."""
        ...

    @property
    def coefficients(self) -> list[int]:
        """Coefficient list [a_0, a_1, ..., a_{n-1}] in [0, q)."""
        ...

    @classmethod
    def from_coefficients(cls, coeffs: list[int], n: int, q: int) -> Self:
        """Create a ring element from a coefficient list.

        Args:
            coeffs: Coefficient list. Padded with zeros if shorter than n.
                Must not exceed length n.
            n: Ring degree (must be a power of 2).
            q: Ring modulus (positive integer).

        Returns:
            Ring element with the given coefficients reduced mod q.

        Raises:
            ValueError: If len(coeffs) > n, or n is not a power of 2.
        """
        ...

    @classmethod
    def zero(cls, n: int, q: int) -> Self:
        """Create the zero element of R_{n,q}.

        Args:
            n: Ring degree (must be a power of 2).
            q: Ring modulus (positive integer).

        Returns:
            The additive identity (all-zero coefficients).
        """
        ...

    @classmethod
    def monomial(cls, degree: int, n: int, q: int) -> Self:
        """Create the monomial X^degree in R_{n,q}.

        Args:
            degree: Exponent of X (must be in [0, n)).
            n: Ring degree (must be a power of 2).
            q: Ring modulus (positive integer).

        Returns:
            Ring element X^degree.

        Raises:
            ValueError: If degree is not in [0, n).
        """
        ...

    def __add__(self, other: "RingElement") -> "RingElement":
        """Add two ring elements coefficient-wise mod q."""
        ...

    def __sub__(self, other: "RingElement") -> "RingElement":
        """Subtract two ring elements coefficient-wise mod q."""
        ...

    def __mul__(self, other: "RingElement | int") -> "RingElement":
        """Multiply by another ring element (negacyclic) or scalar mod q."""
        ...

    def __rmul__(self, other: int) -> "RingElement":
        """Right-multiply by a scalar integer."""
        ...

    def __neg__(self) -> "RingElement":
        """Negate all coefficients mod q."""
        ...

    def __eq__(self, other: object) -> bool:
        """Check equality of ring elements (same degree, modulus, coefficients)."""
        ...

    def __ne__(self, other: object) -> bool:
        """Check inequality of ring elements."""
        ...

    def __repr__(self) -> str:
        """String representation for debugging."""
        ...


# ---------------------------------------------------------------------------
# PIR protocol interfaces (Phase 8)
# ---------------------------------------------------------------------------


class PIRQuery(Protocol):
    """Marker protocol for PIR query types.

    SEC: VIA-C Section 3, compressed query sent from client to server.
    Concrete implementations (e.g., CompressedQuery) satisfy this via
    structural typing.
    """

    ...


class PIRAnswer(Protocol):
    """Marker protocol for PIR answer types.

    SEC: VIA-C Section 3, compressed answer sent from server to client.
    Concrete implementations (e.g., CompressedAnswer) satisfy this via
    structural typing.
    """

    ...


class PIRPublicParams(Protocol):
    """Marker protocol for PIR public parameter types.

    SEC: VIA-C Figure 8, Setup output pp = (pp_qck, pp_rck).
    Concrete implementations (e.g., PublicParams) satisfy this via
    structural typing.
    """

    ...


@runtime_checkable
class PIRClient(Protocol):
    """Protocol for PIR client implementations.

    SEC: VIA-C Figure 8, client-side operations.
    The client generates keys (setup), creates compressed queries (query),
    and recovers plaintext records from compressed answers (recover).
    """

    def setup(self, sampler: DeterministicSampler) -> PIRPublicParams:
        """Generate keys and public parameters.

        Args:
            sampler: Deterministic sampler for reproducible key generation.

        Returns:
            Public parameters to share with the server.
        """
        ...

    def query(self, index: int, sampler: DeterministicSampler) -> PIRQuery:
        """Create a compressed query for the given database index.

        Args:
            index: Flat database index to query.
            sampler: Deterministic sampler for reproducible encryption.

        Returns:
            Compressed query to send to the server.
        """
        ...

    def recover(self, answer: PIRAnswer) -> list[int]:
        """Recover the plaintext record from a compressed answer.

        Args:
            answer: Compressed answer received from the server.

        Returns:
            Plaintext record as a list of integer coefficients mod p.
        """
        ...


@runtime_checkable
class PIRServer(Protocol):
    """Protocol for PIR server implementations.

    SEC: VIA-C Figure 8, server-side operations.
    The server processes compressed queries against the encoded database
    and returns compressed answers.
    """

    def answer(self, query: PIRQuery) -> PIRAnswer:
        """Process a compressed query and return a compressed answer.

        Args:
            query: Compressed query from the client.

        Returns:
            Compressed answer for the client to recover.
        """
        ...


class PIRModule(Protocol):
    """Protocol for PIR module implementations.

    A PIR module bundles a Client class, Server class, and a
    create_params factory function. Enables: ``from pir import via_c;
    client = via_c.Client(params)``.
    """

    Client: type
    Server: type

    def create_params(self, **kwargs: int | str) -> PIRParams:
        """Create PIR parameters from keyword arguments.

        Args:
            **kwargs: Parameter overrides.

        Returns:
            Configured PIRParams instance.
        """
        ...
