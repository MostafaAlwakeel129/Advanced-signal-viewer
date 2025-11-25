import numpy as np
import plotly.graph_objs as go


def create_xor_continuous_plot(signal, fs, channel, record_index, current_step, total_duration=10.0, chunk_size=2.0, threshold=0.05):
    """
    Create simplified continuous XOR plot
    Fixed: 10 second signal, 2 second chunks = 5 chunks
    Shows XOR between consecutive pairs: (1,2), (2,3), (3,4), (4,5)

    Args:
        signal (np.ndarray): Full ECG signal
        fs (int): Sampling frequency
        channel (int): Channel index
        record_index (int): Record index
        current_step (int): Current comparison step (0-3)
        total_duration (float): Total duration (fixed at 10s)
        chunk_size (float): Chunk size (fixed at 2s)
        threshold (float): XOR threshold in mV

    Returns:
        tuple: (figure, total_steps)
    """
    # Fixed parameters
    chunk_samples = int(chunk_size * fs)
    duration_samples = int(total_duration * fs)

    if duration_samples > len(signal):
        duration_samples = len(signal)

    signal_window = signal[:duration_samples, channel]

    # Calculate number of chunks
    num_chunks = int(total_duration / chunk_size)  # Should be 5
    total_steps = num_chunks - 1  # 4 comparisons: (1,2), (2,3), (3,4), (4,5)

    if num_chunks < 2:
        fig = go.Figure()
        fig.add_annotation(
            text="Signal too short for XOR analysis",
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            showarrow=False
        )
        return fig, 0

    # Time array for one chunk
    t_chunk = np.linspace(0, chunk_size, chunk_samples)

    # Get the two chunks to compare
    chunk1_idx = current_step
    chunk2_idx = current_step + 1

    # Extract chunks
    chunk1_start = chunk1_idx * chunk_samples
    chunk1_end = chunk1_start + chunk_samples
    chunk2_start = chunk2_idx * chunk_samples
    chunk2_end = chunk2_start + chunk_samples

    chunk1 = signal_window[chunk1_start:chunk1_end]
    chunk2 = signal_window[chunk2_start:chunk2_end]

    # Calculate XOR (absolute difference)
    min_len = min(len(chunk1), len(chunk2))
    diff = np.abs(chunk1[:min_len] - chunk2[:min_len])

    # Apply threshold
    xor_mask = diff > threshold

    # Create figure
    fig = go.Figure()

    # Plot points where difference <= threshold (matching points)
    matching_mask = ~xor_mask
    if np.any(matching_mask):
        fig.add_trace(go.Scatter(
            x=t_chunk[matching_mask],
            y=diff[matching_mask],
            mode='markers',
            name=f'Matching (≤{threshold:.2f}mV)',
            marker=dict(size=6, color='green', opacity=0.7)
        ))

    # Plot XOR differences (points > threshold)
    if np.any(xor_mask):
        fig.add_trace(go.Scatter(
            x=t_chunk[xor_mask],
            y=diff[xor_mask],
            mode='markers',
            name=f'XOR Differences (>{threshold:.2f}mV)',
            marker=dict(size=8, color='red', opacity=0.7, symbol='x')
        ))

    # Statistics
    num_matching = int(np.sum(matching_mask))
    num_different = int(np.sum(xor_mask))
    total_points = len(diff)
    match_rate = (num_matching / total_points * 100) if total_points > 0 else 0

    # Completion status
    is_complete = (current_step + 1) >= total_steps
    completion_text = " - COMPLETE ✓" if is_complete else ""

    stats_text = f"<br>Matching: {num_matching}/{total_points} ({match_rate:.1f}%) | Different: {num_different}"

    fig.update_layout(
        title=f"ECG Record {record_index} - Continuous XOR{completion_text}<br>"
              f"Lead {channel + 1} | Comparing Chunk {chunk1_idx + 1} vs Chunk {chunk2_idx + 1} "
              f"(Step {current_step + 1}/{total_steps}){stats_text}<br>"
              f"<i>Green = Chunks match | Red X = Chunks differ (XOR = 1)</i>",
        xaxis_title="Time within Chunk [s]",
        yaxis_title="Absolute Difference [mV]",
        height=600,
        hovermode='closest',
        showlegend=True,
        plot_bgcolor='rgba(240,255,240,0.3)' if is_complete else 'white'
    )

    fig.update_xaxes(showgrid=True, gridcolor='lightgray', range=[0, chunk_size])
    fig.update_yaxes(showgrid=True, gridcolor='lightgray', zeroline=True)

    return fig, total_steps

